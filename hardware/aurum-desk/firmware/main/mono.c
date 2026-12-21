#include "ui.h"
#include <string.h>
void start(void) {}
void rect(int x, int y, int w, int h) {
    for (int j = 0; j < h; j++)
        for (int i = 0; i < w; i++)
            ink(x + i, y + j);
}
void label(int x, int y, int h, const char *s) {
    while (*s) {
        const Glyph *g = next(h, &s);
        for (int j = 0; j < h; j++)
            for (int i = 0; i < g->w; i++)
                if (g->bits[j * ((g->w + 7) / 8) + i / 8] & (128u >> (i % 8)))
                    ink(x + i, y + j);
        x += g->w;
    }
}
void render(int mode, const Quote *q) {
    memset(frame, 0, BYTES);
    layout(mode, q);
}
