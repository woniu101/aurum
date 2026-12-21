#pragma once
#include "panel.h"
#include "ui.h"

typedef enum { REF_SKIP, REF_FULL, REF_PART, REF_FAST } RefreshMode;
typedef struct {
    RefreshMode mode;
    // Inclusive SSD1680 addresses. X counts bytes, Y counts gate lines.
    int x0, x1, y0, y1;
    size_t changed;
} RefreshJob;
typedef struct {
    uint8_t previous[RAM_BYTES];
    bool valid, base_ready;
    bool retained; // Only the MCU still has the known ink frame after panel idle.
    bool page_change;
    unsigned streak;
    bool avoid_fast;
    bool sparse_live; // Same quote page, valid differential base only.
    bool continuous;
    unsigned partial_load; // Sum of changed RAM bytes since last successful full.
} RefreshState;

// Single panel, synchronous use. Zero-initialize state on boot or power loss.
PanelResult refresh_frame(RefreshState *state, const uint8_t *next, bool clean, RefreshJob *actual);
PanelResult refresh_sleep(RefreshState *state);
PanelResult refresh_idle(RefreshState *state);
void panel_reset(void);

enum { DEMO_STEPS = 8 };
bool refresh_demo(unsigned step, uint8_t *next);

