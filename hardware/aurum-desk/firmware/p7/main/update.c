#include "update.h"
#ifdef DESK_P9
#include "telemetry.h"
#include "psa/crypto.h"
#include <stdlib.h>
#endif
#include "desk.h"
#include "p6.h"
#include "driver/gpio.h"
#include "esp_app_desc.h"
#include "esp_image_format.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/queue.h"
#include <stdio.h>
#include <string.h>

#if !CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE || !CONFIG_SECURE_SIGNED_ON_UPDATE || !CONFIG_SECURE_SIGNED_APPS_RSA_SCHEME
#error "P7 requires ESP-IDF signed OTA and bootloader rollback"
#endif

static const char *TAG="p7";
static atomic_bool pending, panel_ok, network_ok, writing, lan_active, consumed;
static const esp_partition_t *running;
static QueueHandle_t requests;
static httpd_handle_t lan;
typedef struct {char key[33],digest[65];} Authorization;
static Authorization auth;
static char build_id[9];
static int64_t expires;
static bool rolled_back;
bool update_pending(void) {return pending;}
bool update_busy(void) {return writing || lan_active;}
bool update_power_ok(void) {
#ifdef DESK_P9
    return telemetry_power_ok();
#else
    Energy e=energy();
    return e.supply==USB_ON || (e.supply==C1_AUTO && !gpio_get_level(GPIO_NUM_3) && !on_battery());
#endif
}
static void confirm_task(void *ctx) {
    int64_t start=esp_timer_get_time();
    for(;;) {
        vTaskDelay(pdMS_TO_TICKS(100));
        int64_t elapsed=esp_timer_get_time()-start;
        // A pending image must initialize the network loop, NVS and physical panel.
        // Internet reachability and quote freshness are deliberately not prerequisites.
        if(elapsed>8000000 && panel_ok && network_ok) {
            if(esp_ota_mark_app_valid_cancel_rollback()==ESP_OK) {
                pending=false;
                ESP_LOGI(TAG,"confirmed slot=%s panel=ok network_task=ok",running->label);
                vTaskDelete(NULL);
                return;
            }
            break;
        }
        if(elapsed>40000000) break;
    }
    ESP_LOGE(TAG,"self-test failed, rollback");
    esp_ota_mark_app_invalid_rollback_and_reboot();
    esp_restart();
}
void update_boot(void) {
    requests=xQueueCreate(1,sizeof auth);
    ESP_ERROR_CHECK(requests?ESP_OK:ESP_ERR_NO_MEM);
    running=esp_ota_get_running_partition();
    esp_ota_img_states_t state=ESP_OTA_IMG_UNDEFINED;
    ESP_ERROR_CHECK(esp_ota_get_state_partition(running,&state));
    pending=state==ESP_OTA_IMG_PENDING_VERIFY;
    rolled_back=esp_ota_get_last_invalid_partition()!=NULL;
    esp_app_get_elf_sha256(build_id,sizeof build_id);
    ESP_LOGI(TAG,"boot slot=%s version=%s pending=%d previous_invalid=%d build=%s",running->label,
        esp_app_get_description()->version,(int)pending,rolled_back,build_id);
    if(pending) ESP_ERROR_CHECK(xTaskCreate(confirm_task,"confirm",5120,NULL,5,NULL)==pdPASS?ESP_OK:ESP_ERR_NO_MEM);
}
void update_panel_ok(void) {panel_ok=true;}
esp_err_t update_info(httpd_req_t *r) {
    char json[256];
    const esp_partition_t *dest=esp_ota_get_next_update_partition(NULL);
    snprintf(json,sizeof json,"{\"version\":\"%s\",\"slot\":\"%s\",\"limit\":%u,\"ready\":%d,"
        "\"power\":%d,\"rollback\":%d,\"build\":\"%s\"}",esp_app_get_description()->version,running->label,
        dest?(unsigned)dest->size:0,!pending && !writing,update_power_ok(),rolled_back,build_id);
    httpd_resp_set_type(r,"application/json");
    return httpd_resp_sendstr(r,json);
}
static esp_err_t reject(httpd_req_t *r,const char *error) {
    ESP_LOGW(TAG,"update declined: %s",error);
    httpd_resp_set_status(r,"400 Bad Request");
    httpd_resp_set_hdr(r,"Connection","close");
    httpd_resp_sendstr(r,error);
    return ESP_FAIL;
}
static bool valid_header(const uint8_t *buf) {
    esp_image_header_t ih;
    esp_app_desc_t app;
    memcpy(&ih,buf,sizeof ih);
    memcpy(&app,buf+sizeof ih+sizeof(esp_image_segment_header_t),sizeof app);
    return ih.magic==ESP_IMAGE_HEADER_MAGIC && ih.chip_id==ESP_CHIP_ID_ESP32C3 &&
        app.magic_word==ESP_APP_DESC_MAGIC_WORD &&
        !strncmp(app.project_name,esp_app_get_description()->project_name,sizeof app.project_name);
}
// Only an open setup session or an authorized maintenance window can upload.
esp_err_t update_upload(httpd_req_t *r) {
    char type[48];
    if(pending || writing || !update_power_ok()) return reject(r,"power-or-pending");
    if(httpd_req_get_hdr_value_str(r,"Content-Type",type,sizeof type)!=ESP_OK ||
       strcmp(type,"application/octet-stream")) return reject(r,"type");
    const esp_partition_t *dest=esp_ota_get_next_update_partition(NULL);
    size_t total=r->content_len,done=0;
    if(!dest || dest->address==running->address || total<8192 || total>dest->size || total%4096)
        return reject(r,"size");
    if(atomic_exchange(&writing,true)) return reject(r,"busy");
    ESP_LOGI(TAG,"receiving slot=%s bytes=%u",dest->label,(unsigned)total);
    const char *error="transport";
    esp_ota_handle_t handle=0;
#ifdef DESK_P9
    psa_hash_operation_t hash=PSA_HASH_OPERATION_INIT;
    bool bound=auth.digest[0]!=0;
    if(bound && psa_hash_setup(&hash,PSA_ALG_SHA_256)!=PSA_SUCCESS) {error="digest";goto fail;}
#endif
    uint8_t buf[4096];
    int64_t deadline=esp_timer_get_time()+180000000;
    while(done<total) {
        size_t filled=0;
        while(filled<sizeof buf) {
            if(esp_timer_get_time()>deadline) goto fail;
            int n=httpd_req_recv(r,(char*)buf+filled,sizeof buf-filled);
            if(n<=0) goto fail;
            filled+=n;
        }
        if(!update_power_ok()) {error="power";goto fail;}
#ifdef DESK_P9
        if(bound && psa_hash_update(&hash,buf,filled)!=PSA_SUCCESS) {error="digest";goto fail;}
#endif
        if(!done) {
            if(!valid_header(buf)) {error="target";goto fail;}
            if(esp_ota_begin(dest,OTA_WITH_SEQUENTIAL_WRITES,&handle)!=ESP_OK) {error="begin";goto fail;}
        }
        if(esp_ota_write(handle,buf,filled)!=ESP_OK) {error="write";goto fail;}
        done+=filled;
    }
#ifdef DESK_P9
    if(bound) {
        uint8_t expected[32];
        for(size_t i=0;i<32;i++) {
            char pair[]={auth.digest[2*i],auth.digest[2*i+1],0};
            expected[i]=(uint8_t)strtoul(pair,NULL,16);
        }
        if(psa_hash_verify(&hash,expected,sizeof expected)!=PSA_SUCCESS) {error="digest";goto fail;}
    }
#endif
    esp_err_t result=esp_ota_end(handle);
    handle=0;
    if(result!=ESP_OK) {
        ESP_LOGW(TAG,"esp_ota_end %s",esp_err_to_name(result));
        error="signature";goto fail;
    }
    // Reject a signed prefix with extra data or a signature from an old slot tail.
    esp_image_metadata_t meta={0};
    esp_partition_pos_t pos={.offset=dest->address,.size=total};
    if(esp_image_verify(ESP_IMAGE_VERIFY,&pos,&meta)!=ESP_OK || meta.image_len!=total) {
        ESP_LOGW(TAG,"signed length=%u transfer=%u",(unsigned)meta.image_len,(unsigned)total);
        error="length";goto fail;
    }
    if(!update_power_ok()) {error="power";goto fail;}
    if(esp_ota_set_boot_partition(dest)!=ESP_OK) {error="activate";goto fail;}
    ESP_LOGI(TAG,"verified, reboot to %s",dest->label);
    httpd_resp_set_type(r,"application/json");
    httpd_resp_sendstr(r,"{\"accepted\":true}");
    vTaskDelay(pdMS_TO_TICKS(1400));
    esp_restart();
fail:
#ifdef DESK_P9
    psa_hash_abort(&hash);
#endif
    if(handle) esp_ota_abort(handle);
    writing=false;
    return reject(r,error);
}

// No permanent LAN listener. The USB host chooses a fresh random 128-bit ticket.
// Only the current LAN address is returned on the physical debugging port.
void update_usb(const char *key) {
    if(strlen(key)!=32 || strspn(key,"0123456789abcdef")!=32 || pairing() || pending ||
       update_busy() || !update_power_ok()) return;
    Authorization a={0};
    memcpy(a.key,key,32);
    xQueueSend(requests,&a,0);
    explicit_bzero(&a,sizeof a);
}
#ifdef DESK_P9
bool update_remote(const char *key,const char *digest) {
    if(pairing() || pending || update_busy() || !update_power_ok()) return false;
    Authorization a={0};
    memcpy(a.key,key,32);
    memcpy(a.digest,digest,64);
    bool ok=xQueueSend(requests,&a,0)==pdTRUE;
    explicit_bzero(&a,sizeof a);
    return ok;
}
#endif
static esp_err_t lan_post(httpd_req_t *r) {
    char supplied[33]={0};
    bool match=httpd_req_get_hdr_value_str(r,"X-Aurum-Ticket",supplied,sizeof supplied)==ESP_OK &&
        !memcmp(supplied,auth.key,sizeof auth.key);
    explicit_bzero(supplied,sizeof supplied);
    if(!match || esp_timer_get_time()>=expires || atomic_exchange(&consumed,true))
        return httpd_resp_send_err(r,HTTPD_403_FORBIDDEN,"locked");
    return update_upload(r);
}
bool update_service(bool online) {
    network_ok=true;
    if(lan) {
        if(!writing && (consumed || esp_timer_get_time()>=expires || !online)) {
            httpd_stop(lan);
            lan=NULL;
            explicit_bzero(&auth,sizeof auth);
            lan_active=false;
            ESP_LOGI(TAG,"maintenance closed");
        }
        return true;
    }
    if(writing) return true;
    if(!xQueueReceive(requests,&auth,0)) return false;
    esp_netif_ip_info_t info;
    if(!online || pairing() || !update_power_ok() ||
       esp_netif_get_ip_info(esp_netif_get_handle_from_ifkey("WIFI_STA_DEF"),&info)!=ESP_OK) {
        explicit_bzero(&auth,sizeof auth);
        return false;
    }
    httpd_config_t cfg=HTTPD_DEFAULT_CONFIG();
    cfg.stack_size=14336;
    cfg.server_port=8071;
    cfg.max_open_sockets=2;
    cfg.recv_wait_timeout=10;
    cfg.lru_purge_enable=true;
    httpd_uri_t route={.uri="/firmware",.method=HTTP_POST,.handler=lan_post};
    consumed=false;
    expires=esp_timer_get_time()+60000000;
    lan_active=true;
    if(httpd_start(&lan,&cfg)!=ESP_OK || httpd_register_uri_handler(lan,&route)!=ESP_OK) {
        if(lan) httpd_stop(lan);
        lan=NULL;
        lan_active=false;
        explicit_bzero(&auth,sizeof auth);
        return false;
    }
    ESP_LOGI(TAG,"OTA_READY " IPSTR,IP2STR(&info.ip));
    return true;
}
