#include "lvgl.h"
#include "ui.h"
static lv_display_t *display;
static lv_layer_t *layer;
static int current;
static const Quote *quote;
static uint32_t buffer[(BYTES + 8) / 4];

static bool describe(const lv_font_t *font, lv_font_glyph_dsc_t *d, uint32_t cp,
                     uint32_t following) {
    (void)following;
    if (cp < 32)
        return false;
    const Glyph *g = lookup(font->line_height, cp);
    d->adv_w = d->box_w = g->w;
    d->box_h = g->h;
    d->ofs_x = d->ofs_y = 0;
    d->gid.src = g;
    d->format = LV_FONT_GLYPH_FORMAT_A1;
    return true;
}
static const void *bitmap(lv_font_glyph_dsc_t *d, lv_draw_buf_t *b) {
    const Glyph *g = d->gid.src;
    for (int y = 0; y < g->h; y++)
        for (int x = 0; x < g->w; x++)
            b->data[y * b->header.stride + x] =
                (g->bits[y * ((g->w + 7) / 8) + x / 8] & (128u >> (x % 8))) ? 255 : 0;
    return b;
}
#define FONT(h) {.line_height = h, .get_glyph_dsc = describe, .get_glyph_bitmap = bitmap}
static const lv_font_t fonts[] = {FONT(16), FONT(30), FONT(46), FONT(56)};
void label(int x, int y, int h, const char *s) {
    if (!*s)
        return;
    lv_draw_label_dsc_t d;
    lv_draw_label_dsc_init(&d);
    d.font = &fonts[h == 16 ? 0 : h == 30 ? 1 : h == 46 ? 2 : 3];
    d.text = s;
    d.text_local = 1;
    d.color = lv_color_black();
    lv_area_t a = {x, y, WIDTH - 1, y + h - 1};
    lv_draw_label(layer, &d, &a);
}
void rect(int x, int y, int w, int h) {
    lv_draw_rect_dsc_t d;
    lv_draw_rect_dsc_init(&d);
    d.bg_color = lv_color_black();
    d.bg_opa = LV_OPA_COVER;
    lv_area_t a = {x, y, x + w - 1, y + h - 1};
    lv_draw_rect(layer, &d, &a);
}
static void draw(lv_event_t *e) {
    layer = lv_event_get_layer(e);
    layout(current, quote);
}
static void flush(lv_display_t *disp, const lv_area_t *area, uint8_t *map) {
    (void)area;
    for (int i = 0; i < BYTES; i++)
        frame[i] = ~map[i + 8];
    lv_display_flush_ready(disp);
}
void start(void) {
    lv_init();
    display = lv_display_create(256, HEIGHT);
    lv_display_set_color_format(display, LV_COLOR_FORMAT_I1);
    lv_display_set_buffers(display, buffer, NULL, sizeof buffer, LV_DISPLAY_RENDER_MODE_FULL);
    lv_display_set_flush_cb(display, flush);
    lv_obj_t *screen = lv_display_get_screen_active(display);
    lv_obj_set_style_bg_color(screen, lv_color_white(), 0);
    lv_obj_set_style_bg_opa(screen, LV_OPA_COVER, 0);
    lv_obj_add_event_cb(screen, draw, LV_EVENT_DRAW_MAIN, NULL);
}
void render(int mode, const Quote *q) {
    current = mode;
    quote = q;
    lv_tick_inc(1);
    lv_obj_invalidate(lv_display_get_screen_active(display));
    lv_refr_now(display);
}
