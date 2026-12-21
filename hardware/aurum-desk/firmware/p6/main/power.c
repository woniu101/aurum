#include "p6.h"
#ifdef DESK_P7
#include "update.h"
#endif
#include "controls.h"
#include "esp_sleep.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "esp_log.h"
#include "driver/gpio.h"

static Energy config={USB_ON,300};
static atomic_bool battery,once;
static int64_t began,last_press;
static uint64_t wake;
static bool ext(void) {return !gpio_get_level(GPIO_NUM_3);}
static bool keys(void) {return !gpio_get_level(BTN_MODE)||!gpio_get_level(BTN_SYNC);}
// Only the display task owns config. The manager publishes the complete pair.
static atomic_uint requested;
void energy_request(Energy p) {requested=((unsigned)p.supply<<16)|p.seconds;}
Energy energy(void) {
    unsigned n=requested;
    return (Energy){n>>16,n&65535};
}
bool on_battery(void) {return battery;}
bool wake_mode_key(void) {return wake==BIT0;}
bool wake_setup_keys(void) {
    return (wake&(BIT0|BIT1)) && !gpio_get_level(BTN_MODE) && !gpio_get_level(BTN_SYNC);
}
void energy_init(void) {
    nvs_handle_t h;
    if(nvs_open("desk",NVS_READONLY,&h)==ESP_OK) {
        Energy p;
        size_t n=sizeof p;
        if(nvs_get_blob(h,"power6",&p,&n)==ESP_OK && n==sizeof p && energy_valid(p)) config=p;
        nvs_close(h);
    }
#if defined(DESK_P9) && !AURUM_C1_ADC
    if(config.supply==C1_AUTO) config.supply=USB_ON;
#endif
    energy_request(config);
    if(config.supply==C1_AUTO) {
        gpio_config_t g={.pin_bit_mask=BIT3,.mode=GPIO_MODE_INPUT,.pull_up_en=GPIO_PULLUP_ENABLE};
        ESP_ERROR_CHECK(gpio_config(&g));
    }
    uint32_t cause=esp_sleep_get_wakeup_causes();
    if(cause&BIT(ESP_SLEEP_WAKEUP_GPIO)) wake=esp_sleep_get_gpio_wakeup_status();
    battery=saver(config,config.supply==C1_AUTO && ext());
    began=esp_timer_get_time();
    ESP_LOGI("p6","power=%u saver=%d interval=%us wake=%s mask=%u",config.supply,
        on_battery(),config.seconds,(cause&BIT(ESP_SLEEP_WAKEUP_TIMER))?"timer":wake?"key/power":"boot",(unsigned)wake);
}
void power_step(void) {
    static int64_t changed;
    int64_t now=esp_timer_get_time();
    Energy next=energy();
    if(next.supply!=config.supply || next.seconds!=config.seconds) {
        config=next;
        battery=saver(config,config.supply==C1_AUTO && ext());
        began=last_press=now;
        changed=0;
    }
    if(keys() || pairing()) last_press=now;
    if(config.supply!=C1_AUTO) return;
    if(saver(config,ext())==battery) {changed=0;return;}
    if(!changed) changed=now;
    if(now-changed>=350000) {
        battery=!battery;
        began=now;
        changed=0;
        ESP_LOGI("p6","supply transition saver=%d",on_battery());
    }
}
void power_test(void) {if(!pairing()) once=true;}
bool nap_due(bool finished) {
#ifdef DESK_P7
    if(update_pending() || update_busy()) return false;
#endif
    if(pairing() || keys() || (!battery && !once)) return false;
    int64_t now=esp_timer_get_time();
    if(now-last_press<7000000) return false;
    if(once) return true;
    return now-began>(finished?10000000:35000000);
}
void sleep_now(void) {
#ifdef DESK_P7
    if(update_pending() || update_busy()) return;
#endif
    if(pairing() || keys() || config.supply!=energy().supply ||
       config.seconds!=energy().seconds || (config.supply==C1_AUTO && ext() && !once)) return;
    unsigned sec=once?20:config.seconds;
    // Both keys, and only on C1 the active-low external-power input.
    uint64_t mask=BIT0|BIT1;
    if(config.supply==C1_AUTO && !once) mask|=BIT3;
    if(esp_sleep_enable_timer_wakeup(sec*1000000ULL)!=ESP_OK ||
       esp_sleep_enable_gpio_wakeup_on_hp_periph_powerdown(mask,ESP_GPIO_WAKEUP_GPIO_LOW)!=ESP_OK) {
        ESP_LOGE("p6","wake source unavailable");
        return;
    }
    ESP_LOGI("p6","sleep seconds=%u mask=%u once=%d",sec,(unsigned)mask,(int)once);
    vTaskDelay(pdMS_TO_TICKS(150));
    if(pairing() || keys() || config.supply!=energy().supply ||
       config.seconds!=energy().seconds || (config.supply==C1_AUTO && ext() && !once)) return;
    esp_wifi_stop();
    esp_deep_sleep_start();
}
