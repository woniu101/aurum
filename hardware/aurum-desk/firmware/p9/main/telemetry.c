#include "telemetry.h"
#include "battery.h"
#include "desk.h"
#include "p6.h"
#include "update.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali_scheme.h"
#include "driver/gpio.h"
#include <stdio.h>
#include <inttypes.h>

static portMUX_TYPE lock=portMUX_INITIALIZER_UNLOCKED;
static Status status;
static int64_t source;
static Snapshot latest;
typedef struct {
    int buy,sell;
    int64_t stamp,rest;
    unsigned bank,side,mode,live,streak,kind,ms,status;
    bool busy,fault;
} Painted;
static Painted painted;
void telemetry_busy(bool busy) {
    portENTER_CRITICAL(&lock);
    painted.busy=busy;
    portEXIT_CRITICAL(&lock);
}
void telemetry_fault(void) {
    portENTER_CRITICAL(&lock);
    painted.fault=true;
    painted.busy=false;
    portEXIT_CRITICAL(&lock);
}
void telemetry_rest(int64_t until) {
    portENTER_CRITICAL(&lock);
    painted.rest=until;
    portEXIT_CRITICAL(&lock);
}
void telemetry_painted(const Snapshot *s,unsigned bank,unsigned sell,unsigned mode,bool live,
                       unsigned streak,unsigned kind,unsigned ms,int64_t rest) {
    portENTER_CRITICAL(&lock);
    painted=(Painted){.buy=s->price.buy,.sell=s->price.sell,.stamp=s->price.source_ms,
        .bank=bank,.side=sell,.mode=mode,.live=live,.streak=streak,.kind=kind,
        .ms=ms,.rest=rest,.status=s->status};
    portEXIT_CRITICAL(&lock);
}
void telemetry_panel(char *out,size_t n) {
    Prefs prefs;
    unsigned epoch=quote_epoch(&prefs);
    portENTER_CRITICAL(&lock);
    Painted p=painted;
    Snapshot q=latest;
    portEXIT_CRITICAL(&lock);
    int64_t left=p.rest-esp_timer_get_time();
    unsigned seconds=left>0?(unsigned)((left+999999)/1000000):0;
    unsigned phase=p.fault?4:p.busy?2:seconds?3:p.kind?1:0;
    int price=q.epoch==epoch?(prefs.sell?q.price.sell:q.price.buy):0;
    snprintf(out,n," %u %u %d %u %u %u %d %d %" PRId64 " %u %u %u %u %u %u %u %u",
        prefs.bank,prefs.sell,price,p.bank,p.side,p.mode,p.buy,p.sell,p.stamp,
        p.live,phase,seconds,p.streak,p.kind,p.ms,p.status,effective_poll());
}
static int millivolts=-1;
static bool adc_ready;
static adc_oneshot_unit_handle_t adc;
static adc_cali_handle_t cal;

static bool init_adc(void) {
    gpio_config_t enable={.pin_bit_mask=BIT5,.mode=GPIO_MODE_OUTPUT};
    gpio_config_t usb={.pin_bit_mask=BIT3,.mode=GPIO_MODE_INPUT,.pull_up_en=GPIO_PULLUP_ENABLE};
    if(gpio_config(&enable)!=ESP_OK || gpio_set_level(GPIO_NUM_5,0)!=ESP_OK || gpio_config(&usb)!=ESP_OK)
        return false;
    adc_oneshot_unit_init_cfg_t unit={.unit_id=ADC_UNIT_1};
    adc_oneshot_chan_cfg_t ch={.atten=ADC_ATTEN_DB_12,.bitwidth=ADC_BITWIDTH_DEFAULT};
    adc_cali_curve_fitting_config_t curve={.unit_id=ADC_UNIT_1,.chan=ADC_CHANNEL_4,
        .atten=ADC_ATTEN_DB_12,.bitwidth=ADC_BITWIDTH_DEFAULT};
    return adc_oneshot_new_unit(&unit,&adc)==ESP_OK &&
        adc_oneshot_config_channel(adc,ADC_CHANNEL_4,&ch)==ESP_OK &&
        adc_cali_create_scheme_curve_fitting(&curve,&cal)==ESP_OK;
}
static int sample(void) {
    if(gpio_set_level(GPIO_NUM_5,1)!=ESP_OK) return -1;
    vTaskDelay(pdMS_TO_TICKS(80));
    int values[12],n=0;
    while(n<12) {
        int raw=0,mv=0;
        if(adc_oneshot_read(adc,ADC_CHANNEL_4,&raw)!=ESP_OK || adc_cali_raw_to_voltage(cal,raw,&mv)!=ESP_OK) break;
        int pos=n++;
        while(pos && values[pos-1]>mv) { values[pos]=values[pos-1];pos--; }
        values[pos]=mv;
        vTaskDelay(1);
    }
    gpio_set_level(GPIO_NUM_5,0);
    if(n!=12 || values[9]-values[2]>40) return -1;
    int sum=0;
    for(int i=2;i<10;i++) sum+=values[i];
    int mv=(sum*3+4)/8; // R23 300k / R24 150k
    return battery_percent(mv)<0?-1:mv;
}
void telemetry_update(const Snapshot *q) {
    static bool initialized;
    static int64_t next;
    int mv=millivolts;
    if(AURUM_C1_ADC && !initialized) {
        initialized=true;
        adc_ready=init_adc();
    }
    if(AURUM_C1_ADC && adc_ready && esp_timer_get_time()>=next && !update_busy()) {
        mv=sample();
        next=esp_timer_get_time()+30000000;
    }
    portENTER_CRITICAL(&lock);
    latest=*q;
    status=q->status;
    source=q->price.source_ms;
    millivolts=mv;
    portEXIT_CRITICAL(&lock);
}
bool telemetry_power_ok(void) {
    if(AURUM_C1_ADC && gpio_get_level(GPIO_NUM_3)) return false;
    Energy e=energy();
    return e.supply==USB_ON || (e.supply==C1_AUTO && !gpio_get_level(GPIO_NUM_3) && !on_battery());
}
// Optional serial bench run, RAM only. Never overwrite the user's saved rate.
static atomic_uint bench_end_s;
void bench_live(bool enabled) {
    bench_end_s = enabled && telemetry_power_ok() ? (unsigned)(esp_timer_get_time()/1000000)+910 : 0;
}
unsigned effective_poll(void) {
    if (bench_end_s > esp_timer_get_time()/1000000 && telemetry_power_ok()) return 2;
    return preferences().poll;
}
void telemetry_info(char *out,size_t n) {
    wifi_ap_record_t ap={0};
    int rssi=esp_wifi_sta_get_ap_info(&ap)==ESP_OK?ap.rssi:0;
    portENTER_CRITICAL(&lock);
    int mv=millivolts;
    unsigned epoch=latest.epoch;
    Status q=status;
    int64_t stamp=source;
    portEXIT_CRITICAL(&lock);
    Prefs prefs;
    if(quote_epoch(&prefs)!=epoch) {stamp=0;q=WAIT_WIFI;}
    int supply=AURUM_C1_ADC?(gpio_get_level(GPIO_NUM_3)?3:2):(on_battery()?1:0);
    int pct=supply==3?battery_percent(mv):-1;
    snprintf(out,n,"%d %ld %d %d %d %d %" PRId64 " %u %d",rssi,
        (long)(esp_timer_get_time()/1000000),mv,pct,supply,(int)q,stamp,current_mode(),update_power_ok());
}
