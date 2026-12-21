#include "esp_heap_caps.h"
#include "esp_timer.h"
#include "ui.h"
#include <inttypes.h>
#include <stdio.h>
void app_main(void) {
    size_t before = heap_caps_get_free_size(MALLOC_CAP_8BIT);
    int64_t t = esp_timer_get_time();
    start();
    printf("DEMO RAM sink only. init_us=%" PRId64 " heap_before=%u heap_after=%u\n",
           esp_timer_get_time() - t, (unsigned)before,
           (unsigned)heap_caps_get_free_size(MALLOC_CAP_8BIT));
    for (int m = 0; m < MODES; m++) {
        for (int s = 0; s < CASES; s++) {
            t = esp_timer_get_time();
            render(m, &samples[s]);
            int64_t elapsed = esp_timer_get_time() - t;
            Update u = plan(m);
            accepted(m, u);
            printf("layout=%d case=%d render_us=%" PRId64 " heap_min=%u refresh=%d\n", m, s,
                   elapsed, (unsigned)heap_caps_get_minimum_free_size(MALLOC_CAP_8BIT), u.kind);
        }
    }
}
