#include "desk.h"
#ifdef DESK_P7
#include "update.h"
#ifdef DESK_P8
#include "manage.h"
#endif
#endif
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_random.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "lwip/sockets.h"
#include "nvs.h"
#include <stdatomic.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#ifdef DESK_P6
#include "p6.h"
#endif

extern const char page[] asm("_binary_setup_html_start");
// Start unconfigured C1.4 boards with the rested profile. Existing NVS wins.
#if defined(DESK_P9) && AURUM_C1_ADC
static Prefs prefs={.poll=5};
#else
static Prefs prefs={.poll=2};
#endif
static QueueHandle_t inbox;
static httpd_handle_t server;
static Hotspot hotspot;
static portMUX_TYPE lock=portMUX_INITIALIZER_UNLOCKED;
static bool active, has_saved;
static atomic_bool cancel, trying;
enum { IDLE, BUSY, FAILED, SAVED };
static atomic_int phase;
#ifdef DESK_P6
bool portal_pending(void) {return phase==BUSY;}
#endif

static unsigned epoch=1;
unsigned quote_epoch(Prefs *out) {
    portENTER_CRITICAL(&lock);
    *out=prefs;
    unsigned e=epoch;
    portEXIT_CRITICAL(&lock);
    return e;
}
Prefs preferences(void) {Prefs copy;quote_epoch(&copy);return copy;}
#ifdef DESK_P9
void activate_settings(const Submission *s) {
    portENTER_CRITICAL(&lock);
    if (s->prefs.bank!=prefs.bank || s->prefs.sell!=prefs.sell) ++epoch;
    prefs=s->prefs;
    portEXIT_CRITICAL(&lock);
    energy_request(s->energy);
    remote_page(s->mode);
}
#endif
void portal_init(void) {
    nvs_handle_t h;
    if(nvs_open("desk",NVS_READONLY,&h)==ESP_OK) {
        Prefs p;
        size_t n=sizeof p;
        if(nvs_get_blob(h,"prefs5",&p,&n)==ESP_OK && n==sizeof p && prefs_ok(p)) prefs=p;
        nvs_close(h);
    }
    ESP_LOGI("p5","prefs bank=%u sell=%u poll=%u rotate=%u",prefs.bank,prefs.sell,prefs.poll,prefs.rotate);
    inbox=xQueueCreate(1,sizeof(Submission));
    esp_netif_t *ap=esp_netif_create_default_wifi_ap();
    ESP_ERROR_CHECK(inbox && ap?ESP_OK:ESP_FAIL);
#ifdef DESK_P6
    discovery_init(ap);
    energy_init();
#endif
}
bool apply_settings(const Submission *s) {
    nvs_handle_t h;
#if defined(DESK_P9) && !AURUM_C1_ADC
    if(s->energy.supply==C1_AUTO) return false;
#endif
    if(!prefs_ok(s->prefs) || s->mode>=MODES || nvs_open("desk",NVS_READWRITE,&h)!=ESP_OK) return false;
    esp_err_t r=nvs_set_blob(h,"prefs5",&s->prefs,sizeof s->prefs);
#ifdef DESK_P6
    if(r==ESP_OK) r=nvs_set_blob(h,"power6",&s->energy,sizeof s->energy);
#endif
    if(r==ESP_OK) r=nvs_set_u8(h,"mode",s->mode);
    if(r==ESP_OK) r=nvs_commit(h);
    nvs_close(h);
    if(r==ESP_OK) set_mode(s->mode);
    return r==ESP_OK;
}
bool portal_screen(Hotspot *ap,bool *testing) {
    portENTER_CRITICAL(&lock);
    bool ready=active;
    if(ready && ap) *ap=hotspot;
    portEXIT_CRITICAL(&lock);
    *testing=atomic_load(&trying);
    return ready;
}
void portal_cancel(void) {if(phase!=BUSY && phase!=SAVED && !trying) cancel=true;}
bool cancel_requested(void) {return cancel;}
bool portal_take(Submission *s) {return xQueueReceive(inbox,s,0)==pdTRUE;}
void portal_result(bool success) {
#ifdef DESK_P6
    if(!success && !problem) problem=STORAGE;
#endif
    phase=success?SAVED:FAILED;
    if(success) {
        ESP_LOGI("p5","mobile settings saved, restarting");
        // Let the browser read the acknowledgement. New bank always starts with empty history.
        vTaskDelay(pdMS_TO_TICKS(2600));
        esp_restart();
    }
}

// Accept only a socket addressed to the temporary AP, never the station IP.
static esp_err_t ap_only(httpd_handle_t hd,int sock) {
    struct sockaddr_storage a={0};
    socklen_t n=sizeof a;
    if(getsockname(sock,(struct sockaddr *)&a,&n)) return ESP_FAIL;
    uint32_t addr=0;
    if(a.ss_family==AF_INET) addr=((struct sockaddr_in *)&a)->sin_addr.s_addr;
#if CONFIG_LWIP_IPV6
    if(a.ss_family==AF_INET6) memcpy(&addr,((struct sockaddr_in6 *)&a)->sin6_addr.s6_addr+12,4);
#endif
    return addr==inet_addr("192.168.4.1")?ESP_OK:ESP_FAIL;
}
static bool header(httpd_req_t *r,const char *name,const char *expected) {
    char value[48];
    return httpd_req_get_hdr_value_str(r,name,value,sizeof value)==ESP_OK && !strcmp(value,expected);
}
static esp_err_t serve(httpd_req_t *r) {
    if(!header(r,"Host","192.168.4.1") && !header(r,"Host","192.168.4.1:80"))
#ifdef DESK_P6
        return landing(r);
#else
        return httpd_resp_send_err(r,HTTPD_403_FORBIDDEN,"host");
#endif
    httpd_resp_set_hdr(r,"Cache-Control","no-store");
    httpd_resp_set_hdr(r,"X-Frame-Options","DENY");
    if(!strcmp(r->uri,"/")) {
        httpd_resp_set_type(r,"text/html; charset=utf-8");
        return httpd_resp_sendstr(r,page);
    }
    httpd_resp_set_type(r,"application/json");
#ifdef DESK_P7
    if(!strcmp(r->uri,"/firmware")) {
        if(r->method==HTTP_GET) return update_info(r);
        if(!pairing() || cancel || trying || phase==BUSY || phase==SAVED || !header(r,"X-Aurum","desk"))
            return httpd_resp_send_err(r,HTTPD_403_FORBIDDEN,"busy");
        return update_upload(r);
    }
    if(r->method!=HTTP_GET && (update_pending() || update_busy()))
        return httpd_resp_send_err(r,HTTPD_403_FORBIDDEN,"busy");
#endif
#ifdef DESK_P6
    if(!strcmp(r->uri,"/scan")) return scan_api(r);
#endif
#ifdef DESK_P8
    if(!strcmp(r->uri,"/link") && header(r,"X-Aurum","desk") && phase!=BUSY && phase!=SAVED && !trying)
        return manage_link(r);
#endif
    if(r->method==HTTP_GET) {
        Prefs view=preferences();
        char json[224];
        snprintf(json,sizeof json,"{\"saved\":%d,\"mode\":%u,\"bank\":%u,\"sell\":%u,"
            "\"poll\":%u,\"rotate\":%u,\"phase\":%d}",has_saved,current_mode(),
            view.bank,view.sell,view.poll,view.rotate,atomic_load(&phase));
#ifdef DESK_P6
        size_t pos=strlen(json)-1;
#ifdef DESK_P9
        snprintf(json+pos,sizeof json-pos,",\"c1\":%d}",AURUM_C1_ADC);
        pos=strlen(json)-1;
#endif
        snprintf(json+pos,sizeof json-pos,",\"supply\":%u,\"seconds\":%u,\"error\":%d}",
            energy().supply,energy().seconds,atomic_load(&problem));
#ifdef DESK_P8
        pos=strlen(json)-1;
        snprintf(json+pos,sizeof json-pos,",\"lan\":1}");
#endif
#endif
        ESP_LOGI("p5","mobile status phase=%d",atomic_load(&phase));
        return httpd_resp_sendstr(r,json);
    }
    if(!header(r,"X-Aurum","desk") || !header(r,"Content-Type","application/json") ||
       cancel || trying || phase==BUSY || phase==SAVED)
        return httpd_resp_send_err(r,HTTPD_403_FORBIDDEN,"busy");
    if(!strcmp(r->uri,"/exit")) {
        portal_cancel();
        return httpd_resp_sendstr(r,"{}");
    }
    char body[769];
    int n=0;
    if(!r->content_len || r->content_len>=sizeof body)
        return httpd_resp_send_err(r,HTTPD_400_BAD_REQUEST,"length");
    while(n<r->content_len) {
        int k=httpd_req_recv(r,body+n,r->content_len-n);
        if(k<=0) {explicit_bzero(body,sizeof body);return ESP_FAIL;}
        n+=k;
    }
    body[n]=0;
    Submission s={0};
    bool ok=strlen(body)==n && parse_settings(body,&s) && (s.change_wifi || has_saved);
    explicit_bzero(body,sizeof body);
    if(ok) {
        phase=BUSY;
        ok=xQueueSend(inbox,&s,0)==pdTRUE;
        if(!ok) phase=FAILED;
    }
    explicit_bzero(&s,sizeof s);
    if(!ok) return httpd_resp_send_err(r,HTTPD_400_BAD_REQUEST,"settings");
    return httpd_resp_sendstr(r,"{}");
}
static esp_err_t start_http(void) {
    httpd_config_t c=HTTPD_DEFAULT_CONFIG();
    c.open_fn=ap_only;
#ifdef DESK_P6
    c.uri_match_fn=httpd_uri_match_wildcard;
#endif
    c.stack_size=8192;
#ifdef DESK_P7
    c.stack_size=14336;
    c.max_uri_handlers=10;
    c.recv_wait_timeout=12;
#endif
    c.lru_purge_enable=true;
    c.max_open_sockets=4;
#ifndef DESK_P7
    c.recv_wait_timeout=4;
#endif
    if(httpd_start(&server,&c)!=ESP_OK) return ESP_FAIL;
    const httpd_uri_t routes[]={
        {.uri="/",.method=HTTP_GET,.handler=serve},
        {.uri="/api",.method=HTTP_GET,.handler=serve},
        {.uri="/api",.method=HTTP_POST,.handler=serve},
        {.uri="/exit",.method=HTTP_POST,.handler=serve},
#ifdef DESK_P7
#ifdef DESK_P8
        {.uri="/link",.method=HTTP_POST,.handler=serve},
#endif
        {.uri="/firmware",.method=HTTP_GET,.handler=serve},
        {.uri="/firmware",.method=HTTP_POST,.handler=serve},
#endif
#ifdef DESK_P6
        {.uri="/scan",.method=HTTP_GET,.handler=serve},
        {.uri="/scan",.method=HTTP_POST,.handler=serve},
        {.uri="/*",.method=HTTP_GET,.handler=landing},
#endif
    };
    for(unsigned i=0;i<sizeof routes/sizeof routes[0];i++)
        if(httpd_register_uri_handler(server,&routes[i])!=ESP_OK) return ESP_FAIL;
    return ESP_OK;
}
void portal_service(bool open,bool saved,bool testing) {
    trying=testing;
    if(!open) {
        if(server) httpd_stop(server);
#ifdef DESK_P6
        discovery_end();
#endif
        server=NULL;
        portENTER_CRITICAL(&lock);
        active=false;
        explicit_bzero(&hotspot,sizeof hotspot);
        portEXIT_CRITICAL(&lock);
        ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
        xQueueReset(inbox);
        ESP_LOGI("p5","setup closed");
        return;
    }
    if(server) {
#ifdef DESK_P6
        discovery_step(testing);
#endif
        return;
    }
    has_saved=saved;
    cancel=false;
    phase=IDLE;
    Hotspot temp={0};
    snprintf(temp.ssid,sizeof temp.ssid,"AURUM-%04X",(unsigned)esp_random()&65535);
    for(int i=0;i<12;i++) {
        uint32_t r;
        do {r=esp_random();} while(r>=4294967290U);
        temp.pass[i]='0'+r%10;
    }
    wifi_config_t cfg={0};
    memcpy(cfg.ap.ssid,temp.ssid,sizeof temp.ssid);
    memcpy(cfg.ap.password,temp.pass,sizeof temp.pass);
    cfg.ap.authmode=WIFI_AUTH_WPA2_PSK;
    cfg.ap.max_connection=1;
    cfg.ap.channel=6;
    // Configure WPA2 before enabling the radio. Do not briefly advertise an open AP.
    ESP_ERROR_CHECK(esp_wifi_stop());
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP,&cfg));
    explicit_bzero(&cfg,sizeof cfg);
    ESP_ERROR_CHECK(esp_wifi_start());
    if(start_http()==ESP_OK) {
#ifdef DESK_P6
        discovery_start();
#endif
        portENTER_CRITICAL(&lock);
        hotspot=temp;
        active=true;
        portEXIT_CRITICAL(&lock);
        ESP_LOGI("p5","setup ready");
    } else cancel=true;
    explicit_bzero(&temp,sizeof temp);
}
