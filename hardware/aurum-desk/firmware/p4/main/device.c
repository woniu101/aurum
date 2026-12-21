#include "controls.h"
#ifdef DESK_P7
#include "update.h"
#endif
#include "ui.h"
#include "driver/gpio.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include "nvs.h"
#include <stdatomic.h>
#include <string.h>

static atomic_uint mode;
#ifdef DESK_P9
#include "desk.h"
static atomic_uint presses;
void remote_page(unsigned page) {
    set_mode(page);
    atomic_fetch_add(&presses,1);
}
unsigned page_requests(void) { return atomic_load(&presses); }
#endif
#ifdef DESK_P5
#include "desk.h"
#ifdef DESK_P6
#include "p6.h"
#endif
static atomic_uint selection;
#ifdef DESK_P8
#include "manage.h"
unsigned selected_mode(void) {return atomic_load(&selection);}
#endif
void set_mode(unsigned m) {
    if(m<MODES) {
        atomic_store(&selection,m);
        atomic_store(&mode,m);
    }
}
#endif
static atomic_bool request, setup, pairing_open;
static SemaphoreHandle_t lock;
static Series history;
static bool changed;

void share_series(const Series *s) {
    xSemaphoreTake(lock, portMAX_DELAY);
    if (memcmp(&history, s, sizeof(history))) {
        history = *s;
        changed = true;
    }
    xSemaphoreGive(lock);
}
bool copy_series(Series *s) {
    xSemaphoreTake(lock, portMAX_DELAY);
    bool dirty = changed;
    *s = history;
    changed = false;
    xSemaphoreGive(lock);
    return dirty;
}
bool take_setup(void) { return atomic_exchange(&setup, false); }
bool take_refresh(void) { return atomic_exchange(&request, false); }
unsigned current_mode(void) { return atomic_load(&mode); }
bool pairing(void) { return atomic_load(&pairing_open); }
void set_pairing(bool open) { atomic_store(&pairing_open, open); }

void command(Action a) {
#ifdef DESK_P8
    if(manage_restarting()) return;
#endif
#ifdef DESK_P7
    if(update_busy() || update_pending()) return;
#endif
#ifdef DESK_P5
    if(pairing()) {
#ifdef DESK_P6
        if(a==NEXT_MODE) setup_flip();
#endif
        if(a==OPEN_SETUP) portal_cancel();
        return;
    }
    if(a==NEXT_MODE) {
        set_mode((current_mode()+1)%MODES);
#ifdef DESK_P9
        atomic_fetch_add(&presses,1);
#endif
    }
#else
    if (a == NEXT_MODE) atomic_store(&mode, (current_mode()+1)%MODES);
#endif
    if (a == REQUEST_PRICE) atomic_store(&request, true);
    if (a == OPEN_SETUP) atomic_store(&setup, true);
    ESP_LOGI("p4", "action=%d mode=%u", (int)a, current_mode());
}
void save_mode(unsigned selected) {
    nvs_handle_t h;
    if (nvs_open("desk", NVS_READWRITE, &h) != ESP_OK) {
        ESP_LOGW("p4","mode storage unavailable");
        return;
    }
    esp_err_t r = nvs_set_u8(h,"mode",selected);
    if (r == ESP_OK) r = nvs_commit(h);
    nvs_close(h);
    ESP_LOGI("p4","mode saved=%u result=%d",selected,r);
}
static void buttons(void *arg) {
    Keys keys = {0};
    unsigned stored = current_mode(), previous = stored;
    int64_t edited = 0;
    for (;;) {
        unsigned bits = (!gpio_get_level(BTN_MODE) ? MODE_DOWN : 0) |
                        (!gpio_get_level(BTN_SYNC) ? SYNC_DOWN : 0) |
                        (!gpio_get_level(BTN_BOOT) ? BOOT_DOWN : 0);
        int64_t now = esp_timer_get_time();
        Action a = keys_update(&keys, bits, (uint32_t)(now/1000));
        if (a != NONE) {
            ESP_LOGI("p4","GPIO event=%d", (int)a);
            command(a);
        }
#ifdef DESK_P5
        // Automatic rotation never writes flash. A key picks the next visible page.
        unsigned m = atomic_load(&selection);
        static int64_t rotated;
        int seconds = preferences().rotate;
#ifdef DESK_P9
        static unsigned seen;
        static int old_seconds;
        unsigned seq=page_requests();
        if(seq!=seen || seconds!=old_seconds) {rotated=now;seen=seq;old_seconds=seconds;}
#endif
#ifdef DESK_P6
        if(on_battery()) seconds=0;
#endif
        if(pairing() || m!=previous || a==NEXT_MODE) rotated=now;
        if(seconds && now-rotated >= seconds*1000000LL) {
            atomic_store(&mode,(current_mode()+1)%MODES);
            rotated=now;
        }
#else
        unsigned m = current_mode();
#endif
        if (m != previous) {
            previous = m;
            edited = now;
        }
        if (stored != m && now - edited >= 5000000 && !pairing()) {
            save_mode(m);
            stored = m;
        }
        vTaskDelay(pdMS_TO_TICKS(10));
    }
}
void controls_start(void) {
    nvs_handle_t h;
    uint8_t saved = 0;
    if (nvs_open("desk", NVS_READONLY, &h) == ESP_OK) {
        if (nvs_get_u8(h, "mode", &saved) == ESP_OK && saved < MODES) atomic_store(&mode, saved);
        nvs_close(h);
    }
    ESP_LOGI("p4","boot mode=%u", current_mode());
#ifdef DESK_P5
    atomic_store(&selection,current_mode());
#endif
    lock = xSemaphoreCreateMutex();
    ESP_ERROR_CHECK(lock ? ESP_OK : ESP_ERR_NO_MEM);
    gpio_config_t cfg = {
        .pin_bit_mask = (1ULL<<BTN_MODE)|(1ULL<<BTN_SYNC)|(1ULL<<BTN_BOOT),
        .mode = GPIO_MODE_INPUT, .pull_up_en = GPIO_PULLUP_ENABLE
    };
    ESP_ERROR_CHECK(gpio_config(&cfg));
    ESP_ERROR_CHECK(xTaskCreate(buttons,"keys",4096,NULL,5,NULL)==pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
}
