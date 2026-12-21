#pragma once
#include "market.h"

// Leave the retained image (including its original timestamp) untouched while
// waiting. No connectivity dependency for provisioning or OTA confirmation.
static inline bool hold_first_frame(int64_t elapsed_us, bool setup, Status status,
                                    bool chart_loading, int64_t chart_wait_us) {
    if (setup || elapsed_us >= 8000000) return false;
    if (status == WAIT_WIFI || status == WAIT_TIME) return true;
    return chart_loading && (status == QUOTED || status == STALE) && chart_wait_us < 1000000;
}

// Conservative profile for battery, setup, stale quotes and slower polling.
static inline bool end_display_group(unsigned streak, unsigned burst) {
    return streak >= 4 || burst >= 6;
}

static inline bool continuous_quotes(bool usb, unsigned poll, bool setup, Status status) {
    return usb && poll == 2 && !setup && status == QUOTED;
}

// The display rate limit and the conservative group's rest are independent.
// Switching to live quotes must not inherit a pending three-minute rest.
static inline bool wait_for_display(int64_t now, int64_t due, int64_t rest_until,
                                    bool live, bool urgent, bool switched) {
    return !urgent && !switched && (now < due || (!live && now < rest_until));
}

// Merge quick repeated presses before starting a non-interruptible waveform.
typedef struct { unsigned candidate; int64_t since; } PageFilter;
static inline bool settling(PageFilter *f, unsigned current, unsigned wanted, int64_t now) {
    if (wanted != f->candidate) {
        f->candidate = wanted;
        f->since = now;
    }
    return current != wanted && now - f->since < 160000;
}
