#include "refresh.h"
#include <string.h>

// Compare in native RAM order, not the rotated UI's 32-byte scan lines.
static RefreshJob choose(const RefreshState *s, const uint8_t *next, bool clean) {
    RefreshJob j = {REF_PART, RAM_STRIDE, -1, RAM_ROWS, -1, 0};
    for (int i = 0; i < RAM_BYTES; ++i) {
        if ((s->valid || s->retained) && s->previous[i] == next[i]) continue;
        int x = i % RAM_STRIDE, y = i / RAM_STRIDE;
        if (x < j.x0) j.x0 = x;
        if (x > j.x1) j.x1 = x;
        if (y < j.y0) j.y0 = y;
        if (y > j.y1) j.y1 = y;
        ++j.changed;
    }
    if (!clean && !j.changed) return (RefreshJob){.mode = REF_SKIP};
    // Count actual byte changes including time and plot, not their bounding
    // rectangle. This is a conservative heuristic, not a measured ghost level.
    size_t limit = s->page_change ? RAM_BYTES/2 : RAM_BYTES/4;
    bool heavy = (s->continuous || s->page_change || s->retained) &&
                 (j.changed > limit || s->partial_load + j.changed > 3*RAM_BYTES/4);
    bool known = (s->valid && s->base_ready) || s->retained;
    if (clean || !known || s->streak >= 5 || heavy) j.mode = REF_FULL;
    else if ((j.x1-j.x0+1)*(j.y1-j.y0+1) > RAM_BYTES/2) {
        // Distant price/time changes can span most of the window. Transfer
        // both planes in native order and keep the differential waveform.
        if ((s->sparse_live || s->page_change) && j.changed <= limit) {
            j.x0 = j.y0 = 0;
            j.x1 = RAM_STRIDE - 1;
            j.y1 = RAM_ROWS - 1;
        } else j.mode = s->avoid_fast ? REF_FULL : REF_FAST;
    }
    if (j.mode != REF_PART) {
        j.x0 = j.y0 = 0;
        j.x1 = RAM_STRIDE - 1;
        j.y1 = RAM_ROWS - 1;
    }
    return j;
}

static bool window(RefreshJob j) {
    const uint8_t entry = 3, x[] = {(uint8_t)j.x0, (uint8_t)j.x1};
    const uint8_t y[] = {(uint8_t)j.y0, 0, (uint8_t)j.y1, 0};
    return panel_reg(0x11, &entry, 1) && panel_reg(0x44, x, 2) &&
           panel_reg(0x45, y, 4) && panel_reg(0x4e, x, 1) && panel_reg(0x4f, y, 2);
}

static PanelResult activate(uint8_t control, const char *stage, bool pulse) {
    if (!panel_reg(0x22, &control, 1) || !panel_reg(0x20, NULL, 0)) return PANEL_IO;
    return panel_wait(stage, pulse);
}

// Good Display A32-GDEY0213B74-2FP-20230616, EPD_HW_Init_Fast (not Fast2).
static PanelResult fast(RefreshJob j, const uint8_t *next) {
    if (!panel_reg(0x12, NULL, 0)) return PANEL_IO;
    PanelResult r = panel_wait("fast reset", false);
    if (r != PANEL_OK) return r;
    const uint8_t internal = 0x80, profile[] = {0x64, 0};
    if (!panel_reg(0x18, &internal, 1)) return PANEL_IO;
    r = activate(0xb1, "fast temperature", false);
    if (r != PANEL_OK) return r;
    if (!panel_reg(0x1a, profile, 2)) return PANEL_IO;
    r = activate(0x91, "fast waveform", false);
    if (r != PANEL_OK) return r;
    if (!window(j) || !panel_reg(0x24, next, RAM_BYTES)) return PANEL_IO;
    return activate(0xc7, "fast refresh", true);
}

static PanelResult partial(RefreshJob j, const uint8_t *next) {
    _Alignas(4) static uint8_t region[RAM_BYTES/2];
    const uint8_t border = 0x80;
    size_t w = j.x1 - j.x0 + 1, size = w * (j.y1 - j.y0 + 1);
    const uint8_t *data = next + j.y0 * RAM_STRIDE;
    if (w != RAM_STRIDE) {
        if (size > sizeof region) return PANEL_IO;
        for (int y = j.y0; y <= j.y1; ++y)
            memcpy(region + (y-j.y0)*w, next + y*RAM_STRIDE + j.x0, w);
        data = region;
    }
    if (!panel_reg(0x3c, &border, 1) || !window(j) || !panel_reg(0x24, data, size))
        return PANEL_IO;
    PanelResult r = activate(0xff, "partial refresh", true);
    if (r != PANEL_OK) return r;
    // Restore identical planes after the differential waveform, without another activation.
    if (!window(j) || !panel_reg(0x26, data, size) ||
        !window(j) || !panel_reg(0x24, data, size)) return PANEL_IO;
    return PANEL_OK;
}

PanelResult refresh_frame(RefreshState *s, const uint8_t *next, bool clean, RefreshJob *actual) {
    RefreshJob j = choose(s, next, clean);
    *actual = j;
    if (j.mode == REF_SKIP) return PANEL_OK;
    bool restore = s->retained && j.mode == REF_PART;
    s->valid = s->base_ready = s->retained = false;
    panel_reset();
    PanelResult r;
    if (j.mode == REF_FULL) r = panel_base(next);
    else {
        r = restore ? panel_load_planes(s->previous) : panel_wait("hardware reset", false);
        if (r == PANEL_OK) r = j.mode == REF_FAST ? fast(j, next) : partial(j, next);
    }
    if (r != PANEL_OK) return r;
    memcpy(s->previous, next, RAM_BYTES);
    s->valid = true;
    s->base_ready = j.mode != REF_FAST;
    s->streak = j.mode == REF_FULL ? 0 : s->streak + 1;
    s->partial_load = j.mode == REF_FULL ? 0 : s->partial_load + j.changed;
    return PANEL_OK;
}

PanelResult refresh_sleep(RefreshState *s) {
    s->valid = s->base_ready = s->retained = false;
    const uint8_t sleep = 1;
    return panel_reg(0x10, &sleep, 1) ? PANEL_OK : PANEL_IO;
}

PanelResult refresh_idle(RefreshState *s) {
    bool known = s->valid && s->base_ready;
    PanelResult r = refresh_sleep(s);
    s->retained = known && r == PANEL_OK;
    return r;
}

// One bounded comparison. The last two frames are identical for visual inspection.
bool refresh_demo(unsigned step, uint8_t *next) {
    static const int prices[DEMO_STEPS] = {79539,79539,79538,79588,79011,79539,79419,79419};
    Quote q = samples[step >= 6 ? 1 : 0];
    q.buy = prices[step];
    render(step >= 6 ? 2 : 0, &q);
    panel_pack(next, frame, false);
    return step == DEMO_STEPS - 1;
}
