// Run on the host with main/panel.c. Does not require an attached board.
#include "panel.h"
#include "ui.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint8_t src[BYTES], ram[RAM_BYTES], command;
static int waits, writes, triggers, sleeps, failure, calls;
bool panel_tx(bool data, const uint8_t *p, size_t n) {
    if (++calls == failure) return false;
    if (!data) {
        assert(n == 1);
        command = *p;
        if (command == 0x20) { assert(writes == 2); ++triggers; }
    } else if (command == 0x24 || command == 0x26) {
        assert(n == 4000 && p == ram && command == (writes ? 0x26 : 0x24));
        ++writes;
    } else if (command == 0x10) {
        assert(n == 1 && *p == 1 && waits == 3);
        ++sleeps;
    }
    return true;
}
PanelResult panel_wait(const char *stage, bool pulse) {
    ++waits;
    assert(stage && pulse == (waits == 3));
    if (failure == -waits) return pulse ? PANEL_NO_PULSE : PANEL_BUSY_HIGH;
    return PANEL_OK;
}
static void check_case(int fault, PanelResult expected) {
    failure = fault;
    waits = writes = triggers = sleeps = calls = 0;
    assert(panel_show(ram) == expected);
    assert(sleeps == (expected == PANEL_OK));
    if (fault < 0) assert(triggers == (fault == -3));
}
int main(void) {
    for (int i = 0; i < BYTES; ++i) src[i] = (uint8_t)(i * 137 + i / 9);
    for (int flip = 0; flip < 2; ++flip) {
        panel_pack(ram, src, flip);
        for (int y = 0; y < HEIGHT; ++y)
            for (int x = 0; x < WIDTH; ++x) {
                int col = flip ? HEIGHT - 1 - y : y;
                int row = flip ? x : WIDTH - 1 - x;
                int black = (src[y * STRIDE + x / 8] >> (7 - x % 8)) & 1;
                assert(((ram[row * 16 + col / 8] >> (7 - col % 8)) & 1) != black);
            }
        for (int i = 0; i < RAM_ROWS; ++i) assert((ram[i * 16 + 15] & 63) == 63);
    }
    start();
    panel_demo(ram);
    FILE *out = NULL;
#ifdef _MSC_VER
    fopen_s(&out, "build/bench.pbm", "wb");
#else
    out = fopen("build/bench.pbm", "wb");
#endif
    assert(out);
    fprintf(out, "P4\n250 122\n");
    for (int y = 0; y < HEIGHT; ++y) {
        uint8_t row[STRIDE] = {0};
        for (int x = 0; x < WIDTH; ++x) {
            int dark = !(ram[(249 - x) * 16 + y / 8] & (128u >> (y % 8)));
            if (x == 0 || x == 249 || y == 0 || y == 121) assert(dark);
            if (dark) row[x / 8] |= 128u >> (x % 8);
        }
        assert(memcmp(frame + y * STRIDE, row, STRIDE) == 0);
        assert(fwrite(row, 1, STRIDE, out) == STRIDE);
    }
    fclose(out);
    check_case(0, PANEL_OK);
    int count = calls;
    for (int i = 1; i <= count; ++i) check_case(i, PANEL_IO);
    check_case(-1, PANEL_BUSY_HIGH);
    check_case(-2, PANEL_BUSY_HIGH);
    check_case(-3, PANEL_NO_PULSE);
    printf("PASS 2 orientations, padding, full refresh, %d SPI faults and 3 BUSY faults\n", count);
    return 0;
}

