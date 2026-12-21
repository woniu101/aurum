#include "controls.h"
#include "refresh.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "esp_err.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include <time.h>
#ifdef DESK_P5
#include "desk.h"
#ifdef DESK_P6
#include "p6.h"
#ifdef DESK_P7
#include "update.h"
#ifdef DESK_P9
#include "telemetry.h"
#include "display_policy.h"
#include <inttypes.h>
#endif
#endif
#endif
#include <string.h>
#endif

static const char *const labels[] = {"等待联网","校时中","获取失败","离线旧报价","过期","报价"};
static const char *const modes[] = {"SKIP","FULL","PART","FAST"};

static void draw(unsigned mode, bool setup, const Snapshot *s, const Series *series, uint8_t *image,
                 bool realtime
#ifdef DESK_P9
                 , Prefs view_prefs
#endif
                 ) {
    char stamp[24] = "";
    if (s->price.source_ms) {
        time_t seconds = s->price.source_ms / 1000 + 8 * 3600;
        struct tm cn;
        gmtime_r(&seconds, &cn);
        strftime(stamp, sizeof(stamp), "%m/%d %H:%M:%S", &cn);
    }
    Quote q = {.buy=s->price.buy, .prev_buy=s->price.previous,
               .sell=s->price.sell, .prev_sell=s->price.sell_previous,
               .status=setup ? "配网中" : labels[s->status], .time=stamp,
               .points=series->prices, .count=series->count};
#ifdef DESK_P5
#ifdef DESK_P6
    if(on_battery() && s->status==QUOTED) q.status="节能快照";
#endif
    if(setup) {
        Hotspot ap={0};
        bool testing=false;
        portal_screen(&ap,&testing);
        setup_draw(&ap,testing);
        explicit_bzero(&ap,sizeof ap);
    } else {
#ifdef DESK_P9
        desk_draw(mode,&q,view_prefs);
#else
        desk_draw(mode,&q,preferences());
#endif
    }
#else
    if (setup) {
        q = (Quote){.time="",.status="配网中"};
        mode = 0;
    }
    render(mode,&q);
#endif
#ifdef DESK_P9
    if (!setup && !on_battery() && s->status == QUOTED)
        label(43,104,14,realtime ? "实时" : "日常");
#else
    (void)realtime;
#endif
    panel_pack(image,frame,false);
}

void live_run(uint8_t *image) {
    static RefreshState panel = {.avoid_fast = true};
    QueueHandle_t pending = xQueueCreate(1,sizeof(Snapshot));
    ESP_ERROR_CHECK(pending ? ESP_OK : ESP_ERR_NO_MEM);
    network_start();
    ESP_ERROR_CHECK(xTaskCreate(network_task,"quotes",16384,pending,4,NULL)==pdPASS
                    ? ESP_OK : ESP_ERR_NO_MEM);
    Snapshot shown = {0}, target = {.status=WAIT_WIFI};
    Series series = {0};
    bool started = false, pairing_shown = false, graph_dirty = false;
    int64_t due = 0, last = 0;
    unsigned burst = 0, displayed = 0;
#ifdef DESK_P9
    const int64_t boot = esp_timer_get_time();
    int64_t first_price = 0;
    int64_t rest_until = 0;
    const unsigned initial_mode = current_mode();
    PageFilter pages = {.candidate=initial_mode};
    unsigned handled = page_requests();
#endif
    for (;;) {
        Snapshot msg;
        TickType_t wait = pdMS_TO_TICKS(100);
#ifdef DESK_P9
        int64_t remaining = due - esp_timer_get_time();
        if (remaining > 0 && remaining < 100000)
            wait = pdMS_TO_TICKS(remaining/1000) + 1;
#endif
        if (xQueueReceive(pending,&msg,wait)) target = msg;
#ifdef DESK_P9
        Prefs view_prefs;
        unsigned epoch=quote_epoch(&view_prefs);
        bool waiting=target.epoch!=epoch;
        if(waiting) target=(Snapshot){.status=WAIT_WIFI};
        telemetry_update(&target);
#endif
        int64_t now = esp_timer_get_time();
#ifdef DESK_P6
        power_step();
#endif
        if (panel.valid && now-last > 30000000) {
#ifdef DESK_P9
            bool keep = telemetry_power_ok() && !pairing_shown && shown.status==QUOTED;
            if ((keep ? refresh_idle(&panel) : refresh_sleep(&panel)) != PANEL_OK) break;
#else
            if (refresh_sleep(&panel) != PANEL_OK) break;
#endif
            ESP_LOGI("p4","idle: panel sleep sent");
        }
        unsigned mode = current_mode();
        bool setup = pairing();
        graph_dirty |= copy_series(&series);
#ifdef DESK_P9
        // Keep the last labelled image until a snapshot from the new feed arrives.
        if(waiting && !setup && started && !pairing_shown) continue;
        if(series.epoch!=epoch) {series=(Series){0};graph_dirty=false;}
        bool feed_change=started && !setup && target.epoch!=shown.epoch;
#endif
        bool switched = setup != pairing_shown || (!setup && displayed != mode);
        unsigned check_mode=mode;
#ifdef DESK_P5
        static bool last_testing;
        bool testing=false;
        if (setup && !portal_screen(NULL,&testing)) continue;
        switched |= setup && testing!=last_testing;
#ifdef DESK_P9
        if (view_prefs.sell) check_mode=2;
#else
        if (preferences().sell) check_mode=2;
#endif
#ifdef DESK_P6
        static unsigned last_view;
        static bool last_power;
        unsigned view=setup_view();
        switched |= setup ? view!=last_view : on_battery()!=last_power;
        bool finished=target.price.source_ms && (mode!=3 || series.count>=2);
#ifdef DESK_P9
        bool usb = telemetry_power_ok();
        bool live = continuous_quotes(usb, effective_poll(), setup, target.status);
        bool profile_change = started && live != panel.continuous;
        unsigned requests = page_requests();
        bool page = started && !setup && !pairing_shown && displayed != mode;
        bool manual = page && requests != handled;
        if (!page) handled = requests;
        bool pending_page = settling(&pages,displayed,mode,now);
        switched |= profile_change || feed_change;
        if (!started && (!on_battery() || update_pending()) && mode == initial_mode) {
            if (!first_price && target.price.source_ms) first_price = now;
            if (hold_first_frame(now-boot, setup, target.status, mode==3 && !finished,
                                 now-first_price)) continue;
        }
#endif
        bool redraw_needed=mode_redraw(check_mode,&shown,&target) || (mode==3 && graph_dirty);
        if(!setup && started && !switched && !redraw_needed && nap_due(finished)) {
            if(panel.valid && refresh_sleep(&panel)!=PANEL_OK) break;
            sleep_now();
        }
        // Keep the previous ink image during a scheduled wake until a quote or timeout.
        if(!started && on_battery() && !setup && !finished && now<26000000
#ifdef DESK_P7
           && !update_pending()
#endif
          ) continue;
#endif
#endif
        if (started && !switched && (setup || (!mode_redraw(check_mode,&shown,&target) &&
                                                !(mode==3 && graph_dirty)))) continue;
        bool urgent = started && shown.status==QUOTED && target.status!=QUOTED;
#ifdef DESK_P9
        if (page && pending_page && !urgent) continue;
        bool priority = manual || feed_change || setup != pairing_shown || profile_change ||
                        (!setup && on_battery()!=last_power);
        if (wait_for_display(now,due,rest_until,live,urgent,priority)) continue;
        if (live || urgent || setup != pairing_shown) rest_until = 0;
        panel.page_change = page && usb && !last_power &&
                            shown.status == QUOTED && target.status == QUOTED;
        panel.continuous = live;
#else
        if (now < due && !urgent && !(switched && now-last >= 2000000)) continue;
#endif
        if (now-last >= 180000000) burst = 0;
#ifdef DESK_P9
        draw(mode,setup,&target,&series,image,panel.continuous,view_prefs);
#else
        draw(mode,setup,&target,&series,image,panel.continuous);
#endif
        RefreshJob job;
#ifdef DESK_P9
        panel.sparse_live = started && !setup && !pairing_shown && displayed == mode &&
                            on_battery()==last_power &&
                            shown.status == QUOTED && target.status == QUOTED;
        bool resume = panel.retained;
        bool finish_group = !live && end_display_group(panel.streak, burst);
        bool clean = urgent || (resume && (!usb || !(panel.sparse_live || panel.page_change))) ||
                     (finish_group && ((!panel.valid && !resume) || memcmp(image,panel.previous,RAM_BYTES)));
        const char *reason = !started ? "first" : urgent ? "quote-lost" :
                             page ? "page" : profile_change ? "profile" :
                             finish_group || panel.streak>=5 ? "cleanup" : !panel.valid ? "wake" :
                             switched ? "view" : "content";
        Prefs latest;
        if(!setup && quote_epoch(&latest)!=epoch) continue;
        telemetry_busy(true);
        PanelResult r = refresh_frame(&panel,image,clean,&job);
        handled = requests;
        ESP_LOGI("p9","display=%s reason=%s changed=%u streak=%u load=%u live=%d resume=%d source_ms=%" PRId64,
                 modes[job.mode],reason,(unsigned)job.changed,panel.streak,panel.partial_load,live,resume,
                 target.price.source_ms);
#else
        PanelResult r = refresh_frame(&panel,image,urgent || burst>=6,&job);
#endif
        int64_t done = esp_timer_get_time();
        ESP_LOGI("p4","%s mode=%u setup=%d status=%s buy=%d sell=%d points=%u ms=%d result=%d",
                 modes[job.mode],mode,setup,labels[target.status],target.price.buy,
                 target.price.sell,series.count,(int)((done-now)/1000),r);
#ifdef DESK_P9
        if(r!=PANEL_OK) telemetry_fault();
        else if(job.mode==REF_SKIP) telemetry_busy(false);
        else telemetry_painted(&target,view_prefs.bank,view_prefs.sell,mode,live,panel.streak,
                job.mode,(unsigned)((done-now)/1000),rest_until);
#endif
        if (r != PANEL_OK) break;
#ifdef DESK_P7
        if(job.mode!=REF_SKIP) update_panel_ok();
#endif
        shown = target;
        displayed = mode;
        pairing_shown = setup;
#ifdef DESK_P5
        last_testing=testing;
#ifdef DESK_P6
        last_view=view;
        last_power=on_battery();
#endif
#endif
        graph_dirty = false;
        started = true;
        if (job.mode == REF_SKIP) continue;
        last = done;
        due = now+2000000;
#ifdef DESK_P9
        burst = live ? 0 : burst+1;
        if (finish_group) {
#else
        if (++burst >= 7 || panel.streak >= 5) {
            if (panel.streak >= 5 && refresh_frame(&panel,image,true,&job) != PANEL_OK) break;
#endif
#ifdef DESK_P9
            bool keep = usb && !setup && target.status==QUOTED;
            if ((keep ? refresh_idle(&panel) : refresh_sleep(&panel)) != PANEL_OK) break;
            last = esp_timer_get_time();
            rest_until = last+180000000;
            telemetry_rest(rest_until);
#else
            if (refresh_sleep(&panel) != PANEL_OK) break;
            last = esp_timer_get_time();
            due = last+180000000;
#endif
            burst = 0;
            ESP_LOGI("p4","automatic updates paused 180s");
        }
    }
#ifdef DESK_P9
    telemetry_fault();
#endif
    ESP_LOGE("p4","panel error. No retry.");
}
