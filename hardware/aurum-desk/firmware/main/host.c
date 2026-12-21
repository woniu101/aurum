#include "ui.h"
#include <stdio.h>
#include <string.h>
#include <time.h>
int main(int argc, char **argv) {
    if (argc != 2)
        return 1;
    FILE *out = fopen(argv[1], "wb");
    if (!out)
        return 2;
    start();
    for (int m = 0; m < MODES; m++) {
        for (int s = 0; s < CASES; s++) {
            render(m, &samples[s]);
            Update u = plan(m);
            if (u.kind != (s == 0 || s == 6 ? FULL : PARTIAL))
                return 3;
            if (plan(m).kind != u.kind)
                return 4;
            accepted(m, u);
            if (plan(m).kind != SKIP)
                return 5;
            for (int i = STRIDE - 1; i < BYTES; i += STRIDE)
                if (frame[i] & 63)
                    return 6;
            if (fwrite(frame, 1, BYTES, out) != BYTES)
                return 7;
        }
    }
    if (fclose(out))
        return 8;
    for (int m = 0; m < MODES; m++) {
        clock_t begin = clock();
        for (int i = 0; i < 1000; i++)
            render(m, &samples[i % 2]);
        printf("mode %d: %.1f us/frame\n", m, 1000.0 * (clock() - begin) / CLOCKS_PER_SEC);
    }
    return 0;
}
