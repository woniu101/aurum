#include "refresh.h"
#include "market.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "esp_err.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include <time.h>

static const char *const labels[] = {"等待联网", "校时中", "获取失败", "离线旧报价", "过期", "报价"};
static const char *const modes[] = {"SKIP", "FULL", "PART", "FAST"};

static void draw(const Snapshot *s, uint8_t *image) {
    char stamp[24] = "";
    if (s->price.source_ms) {
        time_t seconds = s->price.source_ms / 1000 + 8 * 3600;
        struct tm cn;
        gmtime_r(&seconds, &cn);
        strftime(stamp, sizeof(stamp), "%m/%d %H:%M:%S", &cn);
    }
    Quote q = {.buy = s->price.buy, .prev_buy = s->price.previous,
               .status = labels[s->status], .time = stamp};
    render(0, &q);
    panel_pack(image, frame, false);
}

void live_run(uint8_t *image) {
    static RefreshState panel = {.avoid_fast = true};
    QueueHandle_t pending = xQueueCreate(1, sizeof(Snapshot));
    ESP_ERROR_CHECK(pending ? ESP_OK : ESP_ERR_NO_MEM);
    network_start();
    ESP_ERROR_CHECK(xTaskCreate(network_task, "quotes", 14336, pending, 4, NULL) == pdPASS
                    ? ESP_OK : ESP_ERR_NO_MEM);
    Snapshot shown = {0}, target;
    bool started = false;
    int64_t due = 0, last = 0;
    unsigned burst = 0;
    for (;;) {
        if (!xQueueReceive(pending, &target, pdMS_TO_TICKS(1000))) continue;
        int64_t now = esp_timer_get_time();
        if (panel.valid && now-last > 30000000) {
            if (refresh_sleep(&panel) != PANEL_OK) break;
            ESP_LOGI("p3", "idle: panel sleep sent");
        }
        if (started && !redraw(&shown, &target)) continue;
        bool urgent = started && shown.status == QUOTED && target.status != QUOTED;
        if (now - last >= 180000000) burst = 0;
        if (now < due && !urgent) continue;
        draw(&target, image);
        RefreshJob job;
        PanelResult r = refresh_frame(&panel, image, urgent || burst >= 6, &job);
        last = esp_timer_get_time();
        ESP_LOGI("p3", "%s status=%s buy=%d changed=%u streak=%u ms=%d result=%d",
                 modes[job.mode], labels[target.status], target.price.buy, (unsigned)job.changed,
                 panel.streak, (int)((last-now)/1000), r);
        if (r != PANEL_OK) break;
        shown = target;
        started = true;
        due = now + 2000000;
        // Bound rapid refresh groups, even if large changes trigger a full redraw early.
        if (++burst >= 7 || (job.mode == REF_PART && panel.streak >= 5)) {
            if (panel.streak >= 5) {
                r = refresh_frame(&panel, image, true, &job);
                if (r != PANEL_OK) break;
                ESP_LOGI("p3", "FULL after 5 partials");
            }
            if (refresh_sleep(&panel) != PANEL_OK) break;
            due = esp_timer_get_time() + 180000000;
            burst = 0;
            ESP_LOGI("p3", "rest 180s; keep newest quote only");
        }
    }
    ESP_LOGE("p3", "panel error. No retry.");
}
