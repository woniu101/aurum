#include "p6.h"
#include "esp_wifi.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "lwip/sockets.h"
#include "cJSON.h"
#include <string.h>
#include <fcntl.h>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"

atomic_int problem,disconnect_code;
static esp_netif_t *iface;
static int dns=-1;
static atomic_bool connected,scanned,requested,scanning;
static int64_t scan_time;
static SemaphoreHandle_t mutex;
static char list[4096]="[]";
static const char home[]="http://192.168.4.1/";

static void events(void *p,esp_event_base_t base,int32_t id,void *data) {
    if(base==IP_EVENT && id==IP_EVENT_ASSIGNED_IP_TO_CLIENT) {
        connected=true;
        ESP_LOGI("p6","phone joined, URL QR");
    } else if(base==WIFI_EVENT && id==WIFI_EVENT_AP_STADISCONNECTED) connected=false;
    else if(base==WIFI_EVENT && id==WIFI_EVENT_SCAN_DONE) scanned=true;
}
unsigned setup_view(void) {return (connected?1:0)+2*atomic_load(&problem);}
void setup_flip(void) {connected=!connected;}
void discovery_init(esp_netif_t *ap) {
    iface=ap;
    mutex=xSemaphoreCreateMutex();
    ESP_ERROR_CHECK(mutex?ESP_OK:ESP_FAIL);
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT,IP_EVENT_ASSIGNED_IP_TO_CLIENT,events,NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT,WIFI_EVENT_AP_STADISCONNECTED,events,NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT,WIFI_EVENT_SCAN_DONE,events,NULL));
}
static void dns_open(void) {
    esp_netif_dhcps_stop(iface);
    uint8_t offer=2;
    esp_netif_dns_info_t d={.ip.type=ESP_IPADDR_TYPE_V4};
    d.ip.u_addr.ip4.addr=inet_addr("192.168.4.1");
    ESP_ERROR_CHECK_WITHOUT_ABORT(esp_netif_dhcps_option(iface,ESP_NETIF_OP_SET,
        ESP_NETIF_DOMAIN_NAME_SERVER,&offer,sizeof offer));
    ESP_ERROR_CHECK_WITHOUT_ABORT(esp_netif_set_dns_info(iface,ESP_NETIF_DNS_MAIN,&d));
    ESP_ERROR_CHECK_WITHOUT_ABORT(esp_netif_dhcps_start(iface));
    dns=socket(AF_INET,SOCK_DGRAM,0);
    struct sockaddr_in dest={.sin_family=AF_INET,.sin_port=htons(53),.sin_addr.s_addr=d.ip.u_addr.ip4.addr};
    if(dns<0 || bind(dns,(struct sockaddr *)&dest,sizeof dest) || fcntl(dns,F_SETFL,O_NONBLOCK)<0) {
        if(dns>=0) close(dns);
        dns=-1;
        ESP_LOGW("p6","DNS unavailable, use QR");
    }
}
static void answer_dns(void) {
    uint8_t packet[528];
    for(int i=0;dns>=0 && i<10;i++) {
        struct sockaddr_in peer;
        socklen_t len=sizeof peer;
        int count=recvfrom(dns,packet,512,0,(struct sockaddr *)&peer,&len);
        if(count<=0) return;
        if((ntohl(peer.sin_addr.s_addr)>>8)!=0xc0a804) continue;
        size_t n=dns_reply(packet,count,sizeof packet);
        if(n) sendto(dns,packet,n,0,(struct sockaddr *)&peer,len);
    }
}
esp_err_t landing(httpd_req_t *r) {
    if(r->method!=HTTP_GET) return httpd_resp_send_err(r,HTTPD_403_FORBIDDEN,"host");
    httpd_resp_set_status(r,"302 Found");
    httpd_resp_set_hdr(r,"Cache-Control","no-store");
    httpd_resp_set_hdr(r,"Location",home);
    ESP_LOGI("p6","portal redirect");
    return httpd_resp_sendstr(r,"<a href='http://192.168.4.1/'>Aurum Desk</a>");
}
static void publish(void) {
    uint16_t n=24;
    wifi_ap_record_t *ap=calloc(n,sizeof *ap);
    if(!ap || esp_wifi_scan_get_ap_records(&n,ap)!=ESP_OK) {
        esp_wifi_clear_ap_list();
        free(ap);
        return;
    }
    cJSON *a=cJSON_CreateArray();
    unsigned shown=0;
    for(unsigned i=0;a && i<n && shown<16;i++) {
        const char *name=(const char *)ap[i].ssid;
        if(!*name) continue;
        bool duplicate=false;
        for(unsigned j=0;j<i;j++) if(!strcmp(name,(char *)ap[j].ssid)) duplicate=true;
        if(duplicate) continue;
        wifi_auth_mode_t auth=ap[i].authmode;
        bool ok=auth==WIFI_AUTH_WPA2_PSK || auth==WIFI_AUTH_WPA_WPA2_PSK ||
                auth==WIFI_AUTH_WPA2_WPA3_PSK || auth==WIFI_AUTH_WPA3_PSK;
        cJSON *item=cJSON_CreateObject();
        if(!item) break;
        cJSON_AddStringToObject(item,"name",name);
        cJSON_AddNumberToObject(item,"rssi",ap[i].rssi);
        cJSON_AddBoolToObject(item,"ok",ok);
        cJSON_AddItemToArray(a,item);
        shown++;
    }
    xSemaphoreTake(mutex,portMAX_DELAY);
    if(!a || !cJSON_PrintPreallocated(a,list,sizeof list,false)) strcpy(list,"[]");
    xSemaphoreGive(mutex);
    cJSON_Delete(a);
    free(ap);
    ESP_LOGI("p6","scan complete count=%u",shown);
}
void scan_clear(void) {
    requested=false;
    if(scanning) {
        esp_wifi_scan_stop();
        esp_wifi_clear_ap_list();
        scanning=false;
    }
    scanned=false;
}
void discovery_start(void) {
    connected=false;
    problem=NORMAL;
    dns_open();
    requested=true;
    scan_time=0;
}
void discovery_end(void) {
    scan_clear();
    if(dns>=0) close(dns);
    dns=-1;
    connected=false;
    problem=NORMAL;
    strcpy(list,"[]");
}
void discovery_step(bool testing) {
    answer_dns();
    if(testing) return;
    int64_t now=esp_timer_get_time();
    if(scanning && scanned) {publish();scanning=false;}
    if(scanning && now-scan_time>7000000) scan_clear();
    if(!scanning && requested && (!scan_time || now-scan_time>=5000000)) {
        requested=false;
        scan_time=now;
        scanned=false;
        wifi_scan_config_t scan={.scan_time.active.max=120};
        scanning=esp_wifi_scan_start(&scan,false)==ESP_OK;
    }
}
esp_err_t scan_api(httpd_req_t *r) {
    if(r->method==HTTP_POST) {
        char marker[8];
        if(httpd_req_get_hdr_value_str(r,"X-Aurum",marker,sizeof marker)!=ESP_OK ||
           strcmp(marker,"desk") || r->content_len) return httpd_resp_send_err(r,HTTPD_403_FORBIDDEN,"scan");
        requested=true;
        return httpd_resp_sendstr(r,"{}");
    }
    if(scanning||requested) return httpd_resp_sendstr(r,"null");
    xSemaphoreTake(mutex,portMAX_DELAY);
    char *copy=strdup(list);
    xSemaphoreGive(mutex);
    if(!copy) return ESP_FAIL;
    esp_err_t result=httpd_resp_sendstr(r,copy);
    free(copy);
    return result;
}
