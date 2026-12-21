#include "../p9/main/battery.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    assert(battery_percent(-1) == -1);
    assert(battery_percent(2799) == -1);
    assert(battery_percent(4301) == -1);
    assert(battery_percent(2800) == 0);
    assert(battery_percent(3750) == 40);
    assert(battery_percent(3800) == 50);
    assert(battery_percent(4200) == 100);
    int last = 0;
    for (int mv = 2800; mv <= 4300; ++mv) {
        int pct = battery_percent(mv);
        assert(pct >= last && pct <= 100);
        last = pct;
    }
    puts("P9 battery curve: 1501 points and invalid inputs OK");
    return 0;
}
