#pragma once
#include <stdbool.h>
#include <stdint.h>
enum { WIDTH = 250, HEIGHT = 122, STRIDE = 32, BYTES = STRIDE * HEIGHT, MODES = 4, CASES = 7 };
typedef struct {
    uint32_t cp;
    int h, w;
    const uint8_t *bits;
} Glyph;
extern const Glyph glyphs[];
typedef struct {
    int buy, sell, prev_buy, prev_sell;
    const char *time, *status;
    const int *points;
    unsigned count;
} Quote;
extern const Quote samples[CASES];
extern uint8_t frame[BYTES];
const Glyph *lookup(int h, uint32_t cp);
const Glyph *next(int h, const char **s);
void start(void);
void render(int mode, const Quote *q);
void layout(int mode, const Quote *q);
void label(int x, int y, int h, const char *s);
void rect(int x, int y, int w, int h);
static inline void ink(int x, int y) {
    if ((unsigned)x < WIDTH && (unsigned)y < HEIGHT)
        frame[y * STRIDE + x / 8] |= 128u >> (x % 8);
}
typedef enum { SKIP, PARTIAL, FULL } Refresh;
typedef struct {
    Refresh kind;
    int left, top, right, bottom;
} Update;
Update plan(int mode);
void accepted(int mode, Update u);
