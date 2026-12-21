#include "panel.h"
#include "ui.h"
#include <string.h>

_Static_assert(WIDTH == 250 && RAM_ROWS == 250 && HEIGHT == 122, "GDEY0213B74 only");

// FPC at left when viewed from the front. Keep unused source gates white.
void panel_pack(uint8_t *dst, const uint8_t *src, bool inverted_mount) {
    memset(dst, 0xff, RAM_BYTES);
    for (int row = 0; row < RAM_ROWS; ++row) {
        int x = inverted_mount ? row : WIDTH - 1 - row;
        for (int col = 0; col < HEIGHT; ++col) {
            int y = inverted_mount ? HEIGHT - 1 - col : col;
            if (src[y * STRIDE + x / 8] & (0x80u >> (x & 7)))
                dst[row * RAM_STRIDE + col / 8] &= ~(0x80u >> (col & 7));
        }
    }
}

bool panel_reg(uint8_t command, const uint8_t *data, size_t n) {
    return panel_tx(false, &command, 1) && (!n || panel_tx(true, data, n));
}
typedef struct { uint8_t reg, len, data[4]; } Setting;
static bool apply(const Setting *seq, size_t n) {
    for (size_t i = 0; i < n; ++i)
        if (!panel_reg(seq[i].reg, seq[i].data, seq[i].len)) return false;
    return true;
}

// Initialize both planes without issuing a visible master activation.
PanelResult panel_load_planes(const uint8_t *pixels) {
    static const Setting init[] = {
        {0x01, 3, {249,0,0}}, {0x3c, 1, {0x05}}, {0x21, 2, {0,0x80}},
        {0x18, 1, {0x80}}, {0x11, 1, {3}},
        {0x44, 2, {0,15}}, {0x45, 4, {0,0,249,0}}
    };
    static const Setting home[] = {{0x4e,1,{0}}, {0x4f,2,{0,0}}};
    PanelResult r = panel_wait("hardware reset", false);
    if (r != PANEL_OK) return r;
    if (!panel_reg(0x12, NULL, 0)) return PANEL_IO;
    r = panel_wait("software reset", false);
    if (r != PANEL_OK) return r;
    if (!apply(init, sizeof init / sizeof *init)) return PANEL_IO;
    // Establish both black and previous-image RAM from a known full frame.
    for (int i = 0; i < 2; ++i)
        if (!apply(home, 2) || !panel_reg(i ? 0x26 : 0x24, pixels, RAM_BYTES))
            return PANEL_IO;
    return PANEL_OK;
}

PanelResult panel_base(const uint8_t *pixels) {
    static const uint8_t full = 0xf7;
    PanelResult r = panel_load_planes(pixels);
    if (r != PANEL_OK) return r;
    if (!panel_reg(0x22, &full, 1) || !panel_reg(0x20, NULL, 0)) return PANEL_IO;
    return panel_wait("full refresh", true);
}

PanelResult panel_show(const uint8_t *pixels) {
    const uint8_t sleep = 1;
    PanelResult r = panel_base(pixels);
    if (r != PANEL_OK) return r;
    return panel_reg(0x10, &sleep, 1) ? PANEL_OK : PANEL_IO;
}

void panel_demo(uint8_t *image) {
    render(0, &samples[0]);
    rect(0, 0, WIDTH, 1);
    rect(0, HEIGHT - 1, WIDTH, 1);
    rect(0, 0, 1, HEIGHT);
    rect(WIDTH - 1, 0, 1, HEIGHT);
    for (int i = 0; i < 4; ++i)
        rect(i & 1 ? WIDTH - 5 : 1, i >= 2 ? HEIGHT - 5 : 1, 4, 4);
    rect(1, 1, 12, 2);
    panel_pack(image, frame, false);
}
