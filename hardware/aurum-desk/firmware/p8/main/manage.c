#include "manage.h"
#ifdef DESK_P9
#include "telemetry.h"
static char challenge[25];
static int64_t valid_until;
#endif
#include "desk.h"
#include "p6.h"
#include "update.h"
#include "esp_app_desc.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_ota_ops.h"
#include "esp_random.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "lwip/sockets.h"
#include "nvs.h"
#include "psa/crypto.h"
#include "freertos/semphr.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

// Discovery is public. The high-entropy pairing code is available only inside
// the physically opened WPA2 setup session. Never log credentials or packets.
static SemaphoreHandle_t guard;
static char id[13], code[25], revision[25], build[9], previous[96];
static atomic_bool restarting;
static atomic_uint address;
void manage_address(uint32_t ip) {address=ip;}
bool manage_restarting(void) {return restarting;}
static void hex(char *out,const uint8_t *in,size_t n) {
    const char *digits="0123456789abcdef";
    for(size_t i=0;i<n;i++){
        out[2*i]=digits[in[i]>>4];
        out[2*i+1]=digits[in[i]&15];
    }
    out[2*n]=0;
}
static void fresh(char *out) {
    uint8_t bytes[12];
    esp_fill_random(bytes,sizeof bytes);
    hex(out,bytes,sizeof bytes);
    explicit_bzero(bytes,sizeof bytes);
}
static bool hex_only(const char *in,size_t n) {
    return strspn(in,"0123456789abcdef")==n;
}
static bool load_code(bool reset) {
    nvs_handle_t h;
    if(nvs_open("desk8",NVS_READWRITE,&h)!=ESP_OK) return false;
    char next[25]={0};
    size_t n=sizeof next;
    esp_err_t e=reset?ESP_ERR_NVS_NOT_FOUND:nvs_get_str(h,"link",next,&n);
    if(e==ESP_ERR_NVS_NOT_FOUND) {
        fresh(next);
        e=nvs_set_str(h,"link",next);
        if(e==ESP_OK) e=nvs_commit(h);
    }
    nvs_close(h);
    bool ok=e==ESP_OK && hex_only(next,24);
    if(ok) {memcpy(code,next,sizeof code);fresh(revision);}
    explicit_bzero(next,sizeof next);
    return ok;
}
esp_err_t manage_link(httpd_req_t *r) {
    if(!guard || !pairing() || update_busy() || update_pending() ||
       r->content_len!=1 || xSemaphoreTake(guard,pdMS_TO_TICKS(300))!=pdTRUE)
        return httpd_resp_send_err(r,HTTPD_403_FORBIDDEN,"locked");
    char op=0,json[100]={0};
    bool ok=httpd_req_recv(r,&op,1)==1 && (op=='?' || (op=='!' && load_code(true)));
    struct in_addr ip={.s_addr=address};
    char last[INET_ADDRSTRLEN]={0};
    if(ip.s_addr) inet_ntop(AF_INET,&ip,last,sizeof last);
    if(ok) snprintf(json,sizeof json,"{\"id\":\"%s\",\"code\":\"%s\",\"ip\":\"%s\"}",id,code,last);
    xSemaphoreGive(guard);
    esp_err_t res=ok?httpd_resp_sendstr(r,json):httpd_resp_send_err(r,HTTPD_400_BAD_REQUEST,"link");
    explicit_bzero(json,sizeof json);
    return res;
}
static bool mac(const char *body,char out[65]) {
    psa_key_attributes_t a=PSA_KEY_ATTRIBUTES_INIT;
    psa_key_id_t key=0;
    psa_algorithm_t algorithm=PSA_ALG_HMAC(PSA_ALG_SHA_256);
    psa_set_key_usage_flags(&a,PSA_KEY_USAGE_SIGN_MESSAGE);
    psa_set_key_type(&a,PSA_KEY_TYPE_HMAC);
    psa_set_key_algorithm(&a,algorithm);
    psa_status_t status=psa_import_key(&a,(const uint8_t*)code,24,&key);
    psa_reset_key_attributes(&a);
    if(status!=PSA_SUCCESS) return false;
    uint8_t tag[32];
    size_t n=0;
    status=psa_mac_compute(key,algorithm,(const uint8_t*)body,strlen(body),tag,sizeof tag,&n);
    psa_destroy_key(key);
    if(status!=PSA_SUCCESS || n!=32) return false;
    hex(out,tag,32);
    return true;
}
static bool authenticated(char *body) {
    char tag[65],*suffix=strrchr(body,' ');
    if(!suffix || strlen(suffix+1)!=64) return false;
    *suffix++=0;
    if(!mac(body,tag)) return false;
    volatile unsigned mismatch=0;
    for(unsigned i=0;i<64;i++) mismatch|=tag[i]^suffix[i];
    return !mismatch;
}
static void snapshot(char values[96]) {
    Prefs p=preferences();
    Energy e=energy();
    snprintf(values,96,"%u %u %u %u %u %u %u",selected_mode(),p.bank,p.sell,p.poll,p.rotate,e.supply,e.seconds);
    if(strcmp(previous,values)) {
        strcpy(previous,values);
        fresh(revision);
    }
}
static bool parse(const char *str,Submission *s) {
    unsigned v[7];
    for(int i=0;i<7;i++) {
        size_t n=strspn(str,"0123456789");
        if(!n || n>4 || (n>1 && *str=='0') || str[n]!=(i==6?0:' ')) return false;
        v[i]=(unsigned)atoi(str);
        str+=n+1;
    }
    if(v[0]>=MODES || v[1]>=BANKS || v[2]>1 || v[5]>2) return false;
    *s=(Submission){.mode=v[0],.prefs={v[1],v[2],v[3],v[4]},.energy={v[5],v[6]}};
    return prefs_ok(s->prefs) && energy_valid(s->energy);
}
static bool available(void) {
    return !pairing() && !update_busy() && !update_pending() && !restarting;
}
static void serve(int sock,struct sockaddr_in *from,char *body) {
    if(!available()) return;
    char out[480];
    if(!strcmp(body,"A8?")) {
        int n=snprintf(out,sizeof out,"A8! %s",id);
        sendto(sock,out,n,0,(struct sockaddr*)from,sizeof *from);
        return;
    }
    // A8 <device> <client nonce> GET | SET <revision> <seven values> <mac>
    if(strlen(body)<109 || strncmp(body,"A8 ",3) || strncmp(body+3,id,12) ||
       body[15]!=' ' || !hex_only(body+16,24) || body[40]!=' ' || !authenticated(body)) return;
    char values[96],tag[65];
    snapshot(values);
    int n=snprintf(out,sizeof out,"A8 %s %.24s ",id,body+16);
    const char *cmd=body+41;
#ifdef DESK_P9
    bool extended=!strcmp(cmd,"INFO2");
    if(extended || !strcmp(cmd,"INFO")) {
        if(esp_timer_get_time()+3000000>=valid_until) {
            fresh(challenge);
            valid_until=esp_timer_get_time()+30000000;
        }
        char metrics[100];
        telemetry_info(metrics,sizeof metrics);
        n+=snprintf(out+n,sizeof out-n,"INFO %s %s %s %s %s %s",esp_app_get_description()->version,
            build,esp_ota_get_running_partition()->label,revision,metrics,challenge);
        if(extended) telemetry_panel(out+n,sizeof out-n-66);
        n=strlen(out);
    } else if(!strncmp(cmd,"FW ",3) && hex_only(cmd+3,24) && cmd[27]==' ' && hex_only(cmd+28,64) && !cmd[92]) {
        const char *result="DENIED";
        if(esp_timer_get_time()<valid_until && !strncmp(cmd+3,challenge,24)) {
            char input[100],ticket[65];
            snprintf(input,sizeof input,"A9 %.92s",cmd);
            if(mac(input,ticket) && update_remote(ticket,cmd+28)) {
                valid_until=0;
                result="ARMED";
            }
            explicit_bzero(ticket,sizeof ticket);
        }
        n+=snprintf(out+n,sizeof out-n,"%s",result);
    } else
#endif
    if(!strcmp(cmd,"GET")) {
        n+=snprintf(out+n,sizeof out-n,"STATE %s %s %s %s",revision,values,build,esp_ota_get_running_partition()->label);
    } else if(!strncmp(cmd,"SET ",4) && hex_only(cmd+4,24) && cmd[28]==' ') {
        Submission s={0};
        const char *result="INVALID";
        if(strncmp(cmd+4,revision,24)) result="CONFLICT";
        else if(parse(cmd+29,&s)) {
            if(!strcmp(values,cmd+29)) result="SAME";
            else if(!available()) return;
            else {
                restarting=true;
                if(apply_settings(&s)) {
                    result="SAVED";
#ifdef DESK_P9
                    activate_settings(&s);
                    snapshot(values);
                    restarting=false;
                    ESP_LOGI("p9","settings applied without restart");
#else
                    ESP_LOGI("p8","parameters committed, reboot");
#endif
                } else {restarting=false;result="ERROR";}
            }
        }
        n+=snprintf(out+n,sizeof out-n,"%s",result);
    } else return;
    if(mac(out,tag)) {
        n+=snprintf(out+n,sizeof out-n," %s",tag);
        sendto(sock,out,n,0,(struct sockaddr*)from,sizeof *from);
    }
    if(restarting) {
        vTaskDelay(pdMS_TO_TICKS(750));
        esp_restart();
    }
}
static void worker(void *arg) {
    for(;;) {
        int sock=socket(AF_INET,SOCK_DGRAM,IPPROTO_UDP);
        struct sockaddr_in local={.sin_family=AF_INET,.sin_port=htons(8072),.sin_addr.s_addr=INADDR_ANY};
        if(sock>=0 && bind(sock,(struct sockaddr*)&local,sizeof local)==0) {
            ESP_LOGI("p8","LAN service ready");
            for(;;) {
                struct sockaddr_in from;
                socklen_t len=sizeof from;
                char buf[256];
                int n=recvfrom(sock,buf,sizeof buf,0,(struct sockaddr*)&from,&len);
                if(n<0) break;
                if(n>0 && n<sizeof buf && !memchr(buf,0,n) && available() &&
                   xSemaphoreTake(guard,0)==pdTRUE) {
                    buf[n]=0;
                    serve(sock,&from,buf);
                    xSemaphoreGive(guard);
                }
                vTaskDelay(pdMS_TO_TICKS(40));
            }
        }
        if(sock>=0) close(sock);
        vTaskDelay(pdMS_TO_TICKS(3000));
    }
}
void manage_start(void) {
    uint8_t sta[6];
    ESP_ERROR_CHECK(esp_read_mac(sta,ESP_MAC_WIFI_STA));
    hex(id,sta,6);
    esp_app_get_elf_sha256(build,sizeof build);
    if(psa_crypto_init()!=PSA_SUCCESS || !load_code(false)) {
        ESP_LOGE("p8","management unavailable");
        return;
    }
    guard=xSemaphoreCreateMutex();
    ESP_ERROR_CHECK(guard && xTaskCreate(worker,"manager",8192,NULL,3,NULL)==pdPASS?ESP_OK:ESP_ERR_NO_MEM);
}
