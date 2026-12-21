#include "market.h"
#ifdef DESK_P9
#include "telemetry.h"
#endif
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <sys/time.h>
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#include "esp_crt_bundle.h"
#include "esp_event.h"
#include "esp_http_client.h"
#include "esp_log.h"
#include "esp_netif_sntp.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "nvs_flash.h"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/queue.h"
#include "freertos/task.h"

#ifdef DESK_P4
#include "controls.h"
#include "nvs.h"
#ifdef DESK_P5
#include "desk.h"
#ifdef DESK_P6
#include "p6.h"
#ifdef DESK_P7
#include "update.h"
#ifdef DESK_P8
#include "manage.h"
#endif
#endif
#endif
#define TAG "p5"
#else
#define TAG "p4"
#endif
#else
#define TAG "p3"
#endif
#define ENDPOINT "https://api.jdjygold.com/gw2/generic/hj/h5/m/cfGetLatestPriceInfo"
enum { HAS_IP = BIT0, SYNCED = BIT1, RECONNECT = BIT2, CONFIGURED = BIT3 };
static EventGroupHandle_t flags;
static int64_t clock_ms(void) {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    return (int64_t)tv.tv_sec * 1000 + tv.tv_usec / 1000;
}
static void synced(struct timeval *tv) {
    if (tv->tv_sec > 1700000000) {
        ESP_LOGI(TAG, "SNTP synced unix_ms=%" PRId64, clock_ms());
        xEventGroupSetBits(flags, SYNCED);
    }
}
static void event(void *ctx, esp_event_base_t base, int32_t id, void *data) {
    if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
#ifdef DESK_P8
        manage_address(((ip_event_got_ip_t*)data)->ip_info.ip.addr);
#endif
        xEventGroupClearBits(flags, RECONNECT);
        xEventGroupSetBits(flags, HAS_IP);
        ESP_LOGI(TAG, "Wi-Fi got IP");
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
#ifdef DESK_P6
        disconnect_code=((wifi_event_sta_disconnected_t *)data)->reason;
#endif
        ESP_LOGW(TAG, "Wi-Fi disconnected reason=%d", ((wifi_event_sta_disconnected_t *)data)->reason);
        xEventGroupClearBits(flags, HAS_IP);
        xEventGroupSetBits(flags, RECONNECT);
    }
}

static int nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    return c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
}
static bool decode(const char *s, uint8_t *dst, size_t min, size_t max) {
    size_t n = strlen(s);
    if ((n & 1) || n < 2*min || n > 2*max) return false;
    for (size_t i = 0; i < n; i += 2) {
        int hi = nibble(s[i]), lo = nibble(s[i+1]);
        if (hi < 0 || lo < 0 || !(hi | lo)) return false;
        dst[i/2] = hi * 16 + lo;
    }
    return true;
}
#ifdef DESK_P4
typedef struct { uint8_t ssid[32], password[64]; } Credentials;
static QueueHandle_t candidates;
static Credentials saved, trial;
static bool have_saved, testing;
static int64_t deadline;

static bool apply_wifi(const Credentials *cred) {
    wifi_config_t cfg = {0};
    memcpy(cfg.sta.ssid, cred->ssid, sizeof(cred->ssid));
    memcpy(cfg.sta.password, cred->password, sizeof(cred->password));
    cfg.sta.threshold.authmode = WIFI_AUTH_WPA2_PSK;
    cfg.sta.pmf_cfg.capable = true;
    if (xEventGroupGetBits(flags) & CONFIGURED) esp_wifi_disconnect();
    xEventGroupClearBits(flags, HAS_IP | RECONNECT | CONFIGURED);
    esp_err_t result = esp_wifi_set_config(WIFI_IF_STA, &cfg);
    explicit_bzero(&cfg,sizeof(cfg));
    if (result != ESP_OK) return false;
    xEventGroupSetBits(flags, CONFIGURED | RECONNECT);
    return true;
}

static void load_wifi(void) {
    nvs_handle_t h;
    size_t size = sizeof(saved);
    if (nvs_open("desk",NVS_READONLY,&h) == ESP_OK) {
        have_saved = nvs_get_blob(h,"wifi1",&saved,&size) == ESP_OK && size == sizeof(saved) &&
                     saved.ssid[0] && saved.password[0] && !saved.password[63];
        nvs_close(h);
    }
    if (have_saved && apply_wifi(&saved)) {
        ESP_LOGI(TAG,"NVS Wi-Fi restored");
    } else {
        have_saved = false;
        set_pairing(true);
        ESP_LOGI(TAG,"setup open: no saved network");
    }
}

static bool commit_wifi(void) {
    nvs_handle_t h;
    if (nvs_open("desk",NVS_READWRITE,&h) != ESP_OK) return false;
    esp_err_t err = nvs_set_blob(h,"wifi1",&trial,sizeof(trial));
    if (err == ESP_OK) err = nvs_commit(h);
    nvs_close(h);
    if (err == ESP_OK) {
        saved = trial;
        have_saved = true;
        return true;
    }
    return false;
}

// Only the network task changes STA configuration. The USB task queues a candidate.
static bool setup_step(int64_t us) {
#ifdef DESK_P5
    static Submission phone;
    static bool mobile;
#ifdef DESK_P6
    static int failures;
#endif
    if(take_setup() && !testing) set_pairing(true);
    if(!pairing()) return false;
    if(!deadline) deadline=us+300000000;
    portal_service(true,have_saved,testing);
    if(!testing && (cancel_requested() || (us>=deadline && !uxQueueMessagesWaiting(candidates)
#ifdef DESK_P6
        && !portal_pending()
#endif
        ))) {
        set_pairing(false);
        portal_service(false,have_saved,false);
        xQueueReset(candidates);
        deadline=0;
        if(have_saved) apply_wifi(&saved);
        return true;
    }
    if(!testing) {
        mobile=portal_take(&phone);
        if(mobile) {
            if(!phone.change_wifi) {
                portal_result(apply_settings(&phone));
                return false;
            }
            memcpy(trial.ssid,phone.wifi.ssid,sizeof trial.ssid);
            memcpy(trial.password,phone.wifi.password,sizeof trial.password);
            explicit_bzero(&phone.wifi,sizeof phone.wifi);
        } else if(!xQueueReceive(candidates,&trial,0)) return false;
        testing=true;
#ifdef DESK_P6
        scan_clear();
        failures=0;
        problem=NORMAL;
        disconnect_code=0;
        deadline=apply_wifi(&trial)?us+35000000:us;
#else
        deadline=apply_wifi(&trial)?us+90000000:us;
#endif
        ESP_LOGI(TAG,"trying network mobile=%d",mobile);
        return true;
    }
#ifdef DESK_P6
    int reason=atomic_exchange(&disconnect_code,0);
    if(reason && reason!=WIFI_REASON_ASSOC_LEAVE && !(xEventGroupGetBits(flags)&HAS_IP)) {
        bool auth=reason==WIFI_REASON_AUTH_FAIL || reason==WIFI_REASON_4WAY_HANDSHAKE_TIMEOUT ||
                  reason==WIFI_REASON_HANDSHAKE_TIMEOUT;
        bool missing=reason==WIFI_REASON_NO_AP_FOUND || reason==WIFI_REASON_NO_AP_FOUND_IN_AUTHMODE_THRESHOLD ||
                     reason==WIFI_REASON_NO_AP_FOUND_W_COMPATIBLE_SECURITY;
        if((auth||missing) && ++failures>=2) {
            problem=auth?AUTH:MISSING;
            deadline=us;
        }
    }
#endif
    if(xEventGroupGetBits(flags)&HAS_IP) {
        wifi_ap_record_t ap;
        if(esp_wifi_sta_get_ap_info(&ap)==ESP_OK && !memcmp(ap.ssid,trial.ssid,sizeof trial.ssid)) {
            if(commit_wifi()) {
                ESP_LOGI(TAG,"NVS Wi-Fi committed");
                explicit_bzero(&trial,sizeof trial);
                testing=false;
                if(mobile) {
                    portal_result(apply_settings(&phone));
                    deadline=us+180000000;
                    return false;
                }
                set_pairing(false);
                portal_service(false,true,false);
                deadline=0;
                return true;
            }
#ifdef DESK_P6
            problem=STORAGE;
#endif
            deadline=us;
        }
    }
    if(us>=deadline) {
#ifdef DESK_P6
        if(problem==NORMAL) problem=TIMEOUT;
        ESP_LOGW("p6","trial rejected problem=%d previous=%d",atomic_load(&problem),have_saved);
#endif
        esp_wifi_disconnect();
        xEventGroupClearBits(flags,HAS_IP|CONFIGURED|RECONNECT);
        explicit_bzero(&trial,sizeof trial);
        testing=false;
#ifdef DESK_P6
        deadline=us+(have_saved?90000000:300000000);
#else
        deadline=us+180000000;
#endif
        portal_result(false);
        ESP_LOGW(TAG,"trial failed, retry available");
        return true;
    }
    return false;
#else
    if (take_setup() && !testing) {
        set_pairing(true);
        deadline = have_saved ? us + 120000000 : 0;
        ESP_LOGI(TAG,"setup open by key");
    }
    if (!testing && pairing() && xQueueReceive(candidates,&trial,0)) {
        testing = true;
        deadline = apply_wifi(&trial) ? us + 90000000 : us;
        ESP_LOGI(TAG,"trying network");
        return true;
    }
    if (testing && (xEventGroupGetBits(flags) & HAS_IP)) {
        wifi_ap_record_t ap;
        if (esp_wifi_sta_get_ap_info(&ap) == ESP_OK &&
            !memcmp(ap.ssid, trial.ssid, sizeof(trial.ssid))) {
            if (commit_wifi()) {
                ESP_LOGI(TAG,"NVS Wi-Fi committed");
                testing = false;
                set_pairing(false);
                explicit_bzero(&trial,sizeof(trial));
                deadline = 0;
            } else {
                ESP_LOGE(TAG,"NVS write failed");
                deadline = us;
            }
        }
    }
    if (deadline && us >= deadline) {
        bool restore = testing;
        if (testing) {
            if (have_saved) apply_wifi(&saved);
            else {
                esp_wifi_disconnect();
                xEventGroupClearBits(flags,HAS_IP|CONFIGURED|RECONNECT);
            }
            explicit_bzero(&trial,sizeof(trial));
        }
        deadline = 0;
        testing = false;
        set_pairing(!have_saved);
        ESP_LOGW(TAG,"setup closed, prior NVS retained");
        return restore;
    }
    return false;
#endif
}
#endif

static void configure(char *line) {
#ifdef DESK_P7
    if(!strncmp(line,"OTA:",4)) {update_usb(line+4);return;}
    if(update_busy() || update_pending()) return;
#ifdef DESK_P9
    if (!pairing() && (!strcmp(line,"LIVE2") || !strcmp(line,"STOP2"))) {
        bench_live(!strcmp(line,"LIVE2"));
        ESP_LOGI("p9","bench poll=%u saved=%u",effective_poll(),preferences().poll);
        return;
    }
#endif
#endif
#ifdef DESK_P4
#ifdef DESK_P6
    if(!strcmp(line,"NAP20")) {power_test();return;}
    if(!strcmp(line,"DROP") && !pairing() && (xEventGroupGetBits(flags)&HAS_IP)) {
        ESP_LOGI("p6","bench disconnect");
        esp_wifi_disconnect();
        return;
    }
#endif
    if (!strcmp(line, "P4?")) {
        ESP_LOGI(TAG,"P4 USB %s", pairing() ? "READY" : "LOCKED");
        return;
    }
    if (!strcmp(line,"MODE")) { command(NEXT_MODE); return; }
    if (!strcmp(line,"REFRESH")) { command(REQUEST_PRICE); return; }
    if (!strcmp(line,"STATUS")) {
        unsigned bits = xEventGroupGetBits(flags);
        ESP_LOGI(TAG,"status mode=%u setup=%d ip=%d clock=%d", current_mode(), pairing(),
                 !!(bits & HAS_IP), !!(bits & SYNCED));
        return;
    }
    if (!pairing() || strncmp(line,"P4W:",4)) return;
    char *sep = strchr(line + 4, ':');
    if (!sep) return;
    *sep++ = 0;
    Credentials candidate = {0};
    if (decode(line+4,candidate.ssid,1,32) && decode(sep,candidate.password,8,63) &&
        xQueueSend(candidates,&candidate,0)) ESP_LOGI(TAG,"P4 USB ACCEPTED");
    explicit_bzero(&candidate,sizeof(candidate));
#else
    if (!strcmp(line, "P3?")) {
        ESP_LOGI(TAG, "P3 USB READY");
        return;
    }
    if (strncmp(line, "P3W:", 4)) return;
    char *sep = strchr(line + 4, ':');
    if (!sep) return;
    *sep++ = 0;
    wifi_config_t cfg = {0};
    cfg.sta.threshold.authmode = WIFI_AUTH_WPA2_PSK;
    cfg.sta.pmf_cfg.capable = true;
    if (decode(line + 4, cfg.sta.ssid, 1, 32) && decode(sep, cfg.sta.password, 8, 63)) {
        if (xEventGroupGetBits(flags) & CONFIGURED) esp_wifi_disconnect();
        if (esp_wifi_set_config(WIFI_IF_STA, &cfg) == ESP_OK) {
            ESP_LOGI(TAG, "P3 USB ACCEPTED");
            xEventGroupSetBits(flags, CONFIGURED | RECONNECT);
        }
    }
    explicit_bzero(&cfg, sizeof(cfg));
#endif
}
static void usb_task(void *arg) {
    char line[204] = {0};
    size_t n = 0;
    for (;;) {
        char c;
        if (usb_serial_jtag_read_bytes(&c, 1, pdMS_TO_TICKS(200)) != 1) continue;
        if (c == '\n') {
            if (n < sizeof(line)) configure(line);
            explicit_bzero(line, sizeof(line));
            n = 0;
        } else if (n < sizeof(line)) line[n++] = c;
    }
}

void network_start(void) {
    flags = xEventGroupCreate();
    ESP_ERROR_CHECK(flags ? ESP_OK : ESP_ERR_NO_MEM);
    usb_serial_jtag_driver_config_t usb = {.tx_buffer_size = 1024, .rx_buffer_size = 512};
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&usb));
    usb_serial_jtag_vfs_use_driver();
    // The Wi-Fi driver is RAM-only. P4 owns the validated profile in its own namespace.
    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    ESP_ERROR_CHECK(esp_netif_create_default_wifi_sta() ? ESP_OK : ESP_FAIL);
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    cfg.nvs_enable = false;
    esp_log_level_set("wifi", ESP_LOG_WARN);
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, event, NULL));
    ESP_ERROR_CHECK(esp_wifi_start());
#ifdef DESK_P4
    candidates = xQueueCreate(1,sizeof(Credentials));
    ESP_ERROR_CHECK(candidates ? ESP_OK : ESP_ERR_NO_MEM);
#ifdef DESK_P5
    portal_init();
#endif
    controls_start();
    load_wifi();
#ifdef DESK_P8
    manage_start();
#endif
#ifdef DESK_P6
    if(wake_setup_keys()) set_pairing(true);
    else if(wake_mode_key() && !pairing()) command(NEXT_MODE);
#endif
    ESP_ERROR_CHECK(xTaskCreate(usb_task,"p4_usb",4096,NULL,5,NULL)==pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
    ESP_LOGI(TAG,"P4 USB %s",pairing() ? "READY" : "LOCKED");
#else
    ESP_ERROR_CHECK(xTaskCreate(usb_task, "p3_usb", 4096, NULL, 5, NULL) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
    ESP_LOGI(TAG, "P3 USB READY");
#endif
}

static char body[4096];
static size_t used;
#ifdef DESK_P4
static Chart chart;
static bool reading_chart;
#endif
static esp_err_t receive(esp_http_client_event_t *e) {
    if (e->event_id == HTTP_EVENT_ON_DATA) {
        size_t n = e->data_len;
#ifdef DESK_P4
        if (reading_chart) return chart_feed(&chart,e->data,n) ? ESP_OK : ESP_FAIL;
#endif
        if (n >= sizeof(body) - used) {
            used = sizeof(body);
            return ESP_FAIL;
        }
        memcpy(body + used, e->data, n);
        used += n;
    }
    return ESP_OK;
}
static esp_http_client_handle_t client;
static void close_client(void) {
    if (client) esp_http_client_cleanup(client);
    client = NULL;
}

#ifdef DESK_P9
// Network task pins one immutable selection across each HTTP request.
static Prefs active_feed;
static bool obsolete(unsigned epoch) {
    Prefs ignored;
    return quote_epoch(&ignored)!=epoch;
}
#endif
static const char *product(void) {
#ifdef DESK_P9
    return bank_sku(active_feed.bank);
#endif
#ifdef DESK_P5
    return bank_sku(preferences().bank);
#else
    return CNCB_SKU;
#endif
}
#ifdef DESK_P4
static bool selling(void) {
#ifdef DESK_P9
    return active_feed.sell;
#endif
#ifdef DESK_P5
    return preferences().sell;
#else
    return false;
#endif
}
#endif
static bool fetch(Price *out, bool *transport_failure) {
    static char form[96];
    *transport_failure = false;
    char url[144];
    snprintf(url, sizeof(url), ENDPOINT "?_=%" PRId64, clock_ms());
    if (!client) {
        esp_http_client_config_t cfg = {
            .url = url, .timeout_ms = 8000, .disable_auto_redirect = true,
            .event_handler = receive, .crt_bundle_attach = esp_crt_bundle_attach,
            .user_agent = "Mozilla/5.0 Aurum/1.0", .method = HTTP_METHOD_POST
        };
        client = esp_http_client_init(&cfg);
        if (!client) return false;
        esp_http_client_set_header(client, "Referer", "https://m.jdjygold.com/");
        esp_http_client_set_header(client, "Cache-Control", "no-cache");
        esp_http_client_set_header(client, "Content-Type", "application/x-www-form-urlencoded");
        snprintf(form,sizeof form,"%s%s%s","reqData=%7B%22productSku%22%3A%22",product(),"%22%7D");
        esp_http_client_set_post_field(client, form, strlen(form));
    }
    used = 0;
    esp_err_t err = esp_http_client_set_url(client, url);
    if (err == ESP_OK) err = esp_http_client_perform(client);
    int code = esp_http_client_get_status_code(client);
    *transport_failure = err != ESP_OK && code <= 0 && !used;
    bool ok = err == ESP_OK && code == 200 && used && used < sizeof(body) &&
              !memchr(body, 0, used) && esp_http_client_is_complete_data_received(client);
    if (ok) {
        body[used] = 0;
        ok = parse_for_sku(body, clock_ms(), out, product());
    }
    if (!ok) {
        ESP_LOGW(TAG, "quote rejected http=%d bytes=%u err=%s", code, (unsigned)used, esp_err_to_name(err));
        close_client();
    }
    return ok;
}

#ifdef DESK_P4
static bool history_get(Price p, Series *series) {
    char form[192];
    snprintf(form,sizeof form,"%s%s%s%s%s","reqData=%7B%22productSku%22%3A%22",product(),
        "%22%2C%22appChannel%22%3A%2211%22%2C%22beginTime%22%3A%22%22%2C%22priceType%22%3A%22",
        selling()?"sell":"buy","%22%7D");
    close_client();
    chart_begin(&chart,p.source_ms);
    esp_http_client_config_t cfg = {
        .url = "https://api.jdjygold.com/gw2/generic/hj/h5/m/cfGetPriceTrendChart",
        .timeout_ms = 8000, .disable_auto_redirect = true, .event_handler = receive,
        .crt_bundle_attach = esp_crt_bundle_attach, .user_agent = "Mozilla/5.0 Aurum/1.0",
        .method = HTTP_METHOD_POST
    };
    client = esp_http_client_init(&cfg);
    if (!client) return false;
    esp_http_client_set_header(client,"Referer","https://m.jdjygold.com/");
    esp_http_client_set_header(client,"Content-Type","application/x-www-form-urlencoded");
    esp_http_client_set_post_field(client, form, strlen(form));
    reading_chart = true;
    bool ok = esp_http_client_perform(client)==ESP_OK && esp_http_client_get_status_code(client)==200 &&
              esp_http_client_is_complete_data_received(client) && chart_finish(&chart);
    reading_chart = false;
    close_client();
    if (ok) *series = chart.series;
    ESP_LOGI(TAG,"history ok=%d bytes=%u minutes=%u",ok,chart.bytes,series->count);
    return ok;
}
#endif
void network_task(void *queue) {
    Snapshot state = {.status = WAIT_WIFI};
    bool ntp = false, ok = false, was_online = false;
    int retry = 2, reconnect = 1;
#ifdef DESK_P6
    unsigned attempts=0;
    int64_t connecting=0;
#endif
    int64_t due = 0, connect_at = 0;
    unsigned unchanged = 0;
    bool retried = false;
#ifdef DESK_P4
    Series series = {0};
    int64_t next_manual = 0, next_history = 0;
    bool manual = false;
#endif
    for (;;) {
        int64_t us = esp_timer_get_time();
#ifdef DESK_P7
        if(update_service((xEventGroupGetBits(flags)&HAS_IP)!=0)) {
            close_client();
            vTaskDelay(pdMS_TO_TICKS(100));
            continue;
        }
#endif
#ifdef DESK_P4
        if (setup_step(us)) {
#ifdef DESK_P6
            attempts=0;
            connecting=0;
#endif
            connect_at = 0;
            reconnect = 1;
            close_client();
        }
#ifdef DESK_P9
        Prefs next_feed;
        unsigned epoch=quote_epoch(&next_feed);
        if(epoch!=state.epoch) {
            close_client();
            state=(Snapshot){.epoch=epoch,.status=WAIT_WIFI};
            series=(Series){.epoch=epoch};
            share_series(&series);
            due=next_history=0;
            unchanged=0;
            ok=retried=false;
            retry=2;
        } else if(next_feed.poll!=active_feed.poll && ok) due=0;
        active_feed=next_feed;
#endif
        if (take_refresh() && us >= next_manual) {
            manual = true;
            next_manual = us + 2000000;
            if (retry == 2) due = 0;
            ESP_LOGI(TAG,"manual price request");
        }
#endif
        EventBits_t bits = xEventGroupGetBits(flags);
        bool online = (bits & HAS_IP) != 0;
#ifdef DESK_P5
        if(pairing() && (!testing || online)) {
            close_client();
            was_online=false;
            due=0;
            vTaskDelay(pdMS_TO_TICKS(40));
            continue;
        }
#endif
        if (!online) {
            close_client();
            retried = false;
#ifdef DESK_P6
            // Recover a stalled association or DHCP exchange even if no event follows.
            if(connecting && us-connecting>18000000 && (bits&CONFIGURED) && !(bits&RECONNECT)) {
                esp_wifi_disconnect();
                xEventGroupSetBits(flags,RECONNECT);
                connecting=0;
            }
#endif
            if ((bits & RECONNECT) && (bits & CONFIGURED) && us >= connect_at) {
                xEventGroupClearBits(flags, RECONNECT);
#ifdef DESK_P6
                connecting=us;
                reconnect=backoff(attempts);
                if(attempts<6) attempts++;
                ESP_LOGI("p6","connect retry window=%d",reconnect);
#endif
                if (esp_wifi_connect() != ESP_OK) xEventGroupSetBits(flags, RECONNECT);
                connect_at = us + reconnect * 1000000LL;
                if (reconnect < 16) reconnect *= 2;
            }
            ok = false;
            due = 0;
        } else {
            reconnect = 1;
#ifdef DESK_P6
            attempts=0;
            connecting=0;
#endif
            if (!ntp) {
                esp_sntp_config_t cfg = ESP_NETIF_SNTP_DEFAULT_CONFIG_MULTIPLE(
                    3, ESP_SNTP_SERVER_LIST("ntp.aliyun.com", "ntp.tencent.com", "pool.ntp.org"));
                cfg.sync_cb = synced;
                cfg.wait_for_sync = false;
                ESP_ERROR_CHECK(esp_netif_sntp_init(&cfg));
                ntp = true;
            } else if (!was_online) esp_netif_sntp_start();
            if ((bits & SYNCED) && us >= due) {
                Price p = {0};
                bool transport_failure;
                bool valid = fetch(&p, &transport_failure);
#ifdef DESK_P9
                if (effective_poll()==2 && telemetry_power_ok()) {
                    ESP_LOGI("p9","poll start_ms=%" PRId64 " http_ms=%u valid=%d source_ms=%" PRId64,
                             us/1000,(unsigned)((esp_timer_get_time()-us)/1000),valid,p.source_ms);
                }
#endif
                // A dead keep-alive socket is not a new price or an offline transition.
                // Retry one read on a fresh connection, but never retry HTTP rejections here.
                if (transport_failure && !retried && (xEventGroupGetBits(flags) & HAS_IP)) {
                    retried = true;
                    due = esp_timer_get_time() + 1000000;
                    vTaskDelay(pdMS_TO_TICKS(200));
                    continue;
                }
                retried = false;
#ifdef DESK_P9
                if(obsolete(epoch)) continue;
#endif
                ok = valid && quote_consistent(state.price,p);
                if (ok) {
                    bool updated = accept_price(&state.price, p);
#ifdef DESK_P4
                    if (manual) ESP_LOGI(TAG,"manual price complete updated=%d",updated);
                    manual = false;
                    if (updated) {
                        push_point(&series,p.source_ms,selling()?p.sell:p.buy);
                        share_series(&series);
                    }
#endif
                    if (updated || ++unchanged == 1 || unchanged % 30 == 0)
                        ESP_LOGI(TAG, "sku=%s %s buy=%d sell=%d prev=%d source_ms=%" PRId64 " age_s=%" PRId64, product(),
                                 updated ? "new" : "unchanged", p.buy, p.sell, p.previous, p.source_ms,
                                 (clock_ms()-p.source_ms)/1000);
                    if (updated) unchanged = 0;
                    retry = 2;
                    bool stale = clock_ms() - p.source_ms > 120000;
                    if (stale) close_client();
#ifdef DESK_P5
#ifdef DESK_P9
                    unsigned period=effective_poll();
#else
                    unsigned period=preferences().poll;
#endif
                    due=us+(stale && period<60 ? 60 : period)*1000000LL;
#else
                    due = us + (stale ? 60000000LL : 2000000LL);
#endif
                } else {
                    close_client();
                    due = esp_timer_get_time() + retry * 1000000LL;
                    retry = retry < 32 ? retry * 2 : 60;
                }
                online = (xEventGroupGetBits(flags) & HAS_IP) != 0;
            }
        }
        was_online = online;
        state.status = online && !(bits & SYNCED) ? WAIT_TIME :
                       quote_status(state.price, clock_ms(), online, ok);
        xQueueOverwrite((QueueHandle_t)queue, &state);
#ifdef DESK_P4
        if (online && ok && state.price.source_ms && series.count < 2 && us >= next_history) {
            next_history = us + 180000000;
            if (history_get(state.price,&series)) {
#ifdef DESK_P9
                if(obsolete(epoch)) continue;
                series.epoch=epoch;
#endif
                push_point(&series,state.price.source_ms,selling()?state.price.sell:state.price.buy);
                share_series(&series);
            }
        }
#endif
#ifdef DESK_P9
        // Avoid adding up to 200 ms to every quote request. Never send a
        // catch-up burst after a slow response or change the retry deadline.
        int64_t left = due - esp_timer_get_time();
        if (online && ok && due > us && left < 200000) {
            vTaskDelay(left > 0 ? pdMS_TO_TICKS(left/1000) + 1 : 1);
            continue;
        }
#endif
        vTaskDelay(pdMS_TO_TICKS(200));
    }
}
