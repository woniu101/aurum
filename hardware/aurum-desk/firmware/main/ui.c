#include "ui.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const int rise[] = {79000, 79090, 79023, 79142, 79280, 79258,
                           79322, 79176, 79200, 79482, 79421, 79539};
static const int fall[] = {79823, 79869, 79738, 79622, 79692, 79573,
                           79613, 79590, 79562, 79472, 79512, 79419};
#define SERIES(p) p, sizeof(p) / sizeof(*p)
const Quote samples[CASES] = {
    {79539, 79139, 79134, 78734, "12/15 14:32", "演示", SERIES(rise)},
    {79419, 79019, 79539, 79139, "12/15 14:36", "演示", SERIES(fall)},
    {79539, 79139, 79539, 79139, "12/15 14:40", "演示", NULL, 0},
    {79539, 79139, 79134, 78734, "12/14 15:30", "演示 离线旧报价", SERIES(rise)},
    {102359, 101959, 0, 0, "12/15 14:42", "演示", NULL, 0},
    {0, 0, 0, 0, "", "演示 等待联网", NULL, 0},
    {79539, 79139, 79134, 78734, "12/15 09:12", "演示 过期", SERIES(rise)}};
uint8_t frame[BYTES];
const Glyph *lookup(int h, uint32_t cp) {
    for (const Glyph *g = glyphs; g->cp; g++)
        if (g->h == h && g->cp == cp)
            return g;
    abort(); // Demo only. Fail a fixture with any missing glyph.
}
const Glyph *next(int h, const char **s) {
    unsigned c = (unsigned char)*(*s)++;
    if (c >= 128) {
        int n = c >= 224 ? 2 : 1;
        c &= n == 2 ? 15 : 31;
        while (n--)
            c = c * 64 + ((unsigned char)*(*s)++ & 63);
    }
    return lookup(h, c);
}
static int width(int h, const char *s) {
    int w = 0;
    while (*s)
        w += next(h, &s)->w;
    return w;
}
static void right(int edge, int y, int h, const char *s) { label(edge - width(h, s), y, h, s); }
static void arrow(int x, int y, int diff) {
    if (!diff) {
        rect(x, y + 6, 14, 2);
        return;
    }
    int off = diff > 0 ? 11 : 0;
    rect(x + off, y, 3, 14);
    rect(x, y + 11 - off, 14, 3);
    for (int i = 1; i < 12; i++)
        rect(x + i, y + 12 - i, 2, 2);
}
static void price(int cents, int prev, int center, int y, int size, int limit) {
    char s[24] = "--";
    if (cents)
        snprintf(s, sizeof s, "%d.%02d", cents / 100, cents % 100);
    int extra = prev && cents ? 22 : 0;
    int h = size;
    while (width(h, s) + extra > limit && h > 16)
        h = h == 56 ? 46 : h == 46 ? 30 : 16;
    int w = width(h, s);
    int x = center - (w + extra) / 2;
    label(x, y + (size - h) / 2, h, s);
    if (extra)
        arrow(x + w + 8, y + size / 2 - 7, cents - prev);
}
static void trend(const Quote *q) {
    if (q->count < 2) {
        label(95, 73, 16, "暂无数据");
        return;
    }
    int lo = q->points[0], hi = lo;
    for (unsigned i = 1; i < q->count; i++) {
        if (q->points[i] < lo)
            lo = q->points[i];
        if (q->points[i] > hi)
            hi = q->points[i];
    }
    int last = 0;
    for (int x = 0; x < 232; x++) {
        int pos = x * (q->count - 1), i = pos / 232, r = pos % 232;
        int64_t v = (int64_t)(q->points[i] - lo) * (232 - r) + (int64_t)(q->points[i + 1] - lo) * r;
        int y = hi == lo ? 80 : 94 - (int)(v * 29 / ((int64_t)(hi - lo) * 232));
        if (!x)
            last = y;
        rect(x + 8, y < last ? y : last, 1, abs(y - last) + 2);
        last = y;
    }
}
void layout(int mode, const Quote *q) {
    label(7, 102, 16, q->status);
    right(243, 102, 16, q->time);
    if (mode == 1) {
        price(q->buy, q->prev_buy, 125, 22, 56, 242);
        return;
    }
    label(7, 4, 16, "中信银行");
#ifdef DESK_P4
    if (mode == 3) right(243, 4, 16, "分钟 买入价 元/克");
    else
#endif
    right(243, 4, 16, mode == 2 ? "元/克" : "买入价 元/克");
    rect(7, 23, 236, 1);
    if (mode == 2) {
        label(7, 35, 16, "买入价");
        label(7, 72, 16, "卖出价");
        price(q->buy, q->prev_buy, 153, 28, 30, 178);
        price(q->sell, q->prev_sell, 153, 65, 30, 178);
    } else if (mode == 3) {
        price(q->buy, q->prev_buy, 125, 28, 30, 232);
        trend(q);
    } else {
        price(q->buy, q->prev_buy, 125, 27, 46, 236);
        char info[40] = "昨收 --";
        if (q->prev_buy)
            snprintf(info, sizeof info, "昨收 %d.%02d", q->prev_buy / 100, q->prev_buy % 100);
        label((250 - width(16, info)) / 2, 78, 16, info);
    }
}
static uint8_t prior[BYTES];
static int previous = -1, partials;
Update plan(int mode) {
    if (mode != previous)
        return (Update){FULL, 0, 0, 255, 121};
    Update u = {SKIP, 256, 122, -1, -1};
    for (int i = 0; i < BYTES; i++) {
        if (prior[i] == frame[i])
            continue;
        int x = i % STRIDE * 8, y = i / STRIDE;
        if (x < u.left)
            u.left = x;
        if (y < u.top)
            u.top = y;
        if (x + 7 > u.right)
            u.right = x + 7;
        u.bottom = y;
        u.kind = PARTIAL;
    }
    if (u.kind == PARTIAL && partials >= 5)
        return (Update){FULL, 0, 0, 255, 121};
    return u;
}
void accepted(int mode, Update u) {
    if (u.kind == SKIP)
        return;
    memcpy(prior, frame, BYTES);
    previous = mode;
    partials = u.kind == FULL ? 0 : partials + 1;
}
