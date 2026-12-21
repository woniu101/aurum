// Mock the controller RAM and inspect the contents at the instant of activation.
#include "refresh.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#ifdef CHECK_P9
#include "desk.h"
#include "display_policy.h"
#endif

static RefreshState state;
static uint8_t image[RAM_BYTES], bw[RAM_BYTES], old[RAM_BYTES];
static uint8_t reg, control, x0, x1, y0, y1, x, y;
static int calls, fail, waits, fail_wait, updates, preloads, resets, sleeps, profile;
static const char *names[] = {"skip", "full", "part", "fast"};

void panel_reset(void) { ++resets; profile = 0; }

PanelResult panel_wait(const char *name, bool pulse) {
    assert(name);
    if (++waits == fail_wait) return pulse ? PANEL_NO_PULSE : PANEL_BUSY_HIGH;
    return PANEL_OK;
}

bool panel_tx(bool data, const uint8_t *p, size_t n) {
    if (++calls == fail) return false;
    if (!data) {
        assert(n == 1);
        reg = *p;
        if (reg != 0x20) return true;
        if (control == 0xb1 || control == 0x91) {
            assert(profile == (control == 0xb1 ? 0 : 2));
            ++profile;
            ++preloads;
            return true;
        }
        assert(!memcmp(image, bw, RAM_BYTES));
        if (control == 0xff) {
            assert(!memcmp(old, state.previous, RAM_BYTES));
        } else {
            assert(x0 == 0 && x1 == 15 && y0 == 0 && y1 == 249);
            if (control == 0xf7) assert(!memcmp(old, image, RAM_BYTES));
            else assert(control == 0xc7 && profile == 3);
        }
        ++updates;
        return true;
    }
    switch (reg) {
    case 0x10: assert(n == 1 && *p == 1); ++sleeps; break;
    case 0x11: assert(*p == 3); break;
    case 0x1a: assert(n == 2 && *p == 0x64 && !p[1] && profile == 1); ++profile; break;
    case 0x22: control = *p; break;
    case 0x44: assert(n == 2); x0=p[0]; x1=p[1]; break;
    case 0x45: assert(n == 4 && !p[1] && !p[3]); y0=p[0]; y1=p[2]; break;
    case 0x4e: x=*p; break;
    case 0x4f: assert(n == 2 && !p[1]); y=*p; break;
    case 0x24:
    case 0x26: {
        assert(x == x0 && y == y0 && x0 <= x1 && y0 <= y1 && x1 < 16 && y1 < 250);
        size_t w = x1-x0+1;
        assert(n == w * (y1-y0+1));
        for (int row = y0; row <= y1; ++row)
            memcpy((reg == 0x24 ? bw : old) + row*16+x0, p+(row-y0)*w, w);
        break;
    }
    }
    return true;
}

static RefreshJob draw(bool clean, RefreshMode mode) {
    int before = calls, count = updates, reset = resets;
    RefreshJob job;
    assert(refresh_frame(&state, image, clean, &job) == PANEL_OK);
    assert(job.mode == mode);
    assert(updates == count + (mode != REF_SKIP));
    assert(resets == reset + (mode != REF_SKIP));
    if (mode == REF_SKIP) assert(calls == before);
    assert(!memcmp(image, state.previous, RAM_BYTES));
    return job;
}

static void prepare(RefreshMode mode) {
    memset(&state, 0, sizeof state);
    memset(image, 0xff, RAM_BYTES);
    fail = fail_wait = 0;
    if (mode != REF_FULL) draw(false, REF_FULL);
    if (mode == REF_FAST) memset(image, 0, RAM_BYTES);
    else image[0] ^= 0x80;
    calls = waits = 0;
}

static void lose_ram(void) {
    assert(refresh_idle(&state)==PANEL_OK && state.retained && !state.valid);
    memset(bw,0x55,sizeof bw);
    memset(old,0xaa,sizeof old);
    calls=waits=0;
}

static void faults(RefreshMode mode, bool wake) {
    prepare(mode);
    if (wake) lose_ram();
    draw(false, mode);
    int nw = waits, nc = calls;
    for (int i = 1; i <= nc+nw; ++i) {
        prepare(mode);
        if (wake) lose_ram();
        if (i <= nc) fail = i;
        else fail_wait = i-nc;
        RefreshState before = state;
        RefreshJob j;
        assert(refresh_frame(&state, image, false, &j) != PANEL_OK);
        assert(!state.retained && !state.valid && !state.base_ready && state.streak == before.streak);
        assert(!memcmp(state.previous, before.previous, RAM_BYTES));
        fail = fail_wait = 0;
        draw(false, REF_FULL);
    }
    printf("PASS %s%s: %d SPI faults + %d BUSY faults\n", wake?"wake ":"",names[mode], nc, nw);
}

#ifdef CHECK_P9
static void check_p9(void) {
    assert(hold_first_frame(0,false,WAIT_WIFI,false,0));
    assert(hold_first_frame(7999999,false,WAIT_TIME,false,0));
    assert(!hold_first_frame(8000000,false,WAIT_WIFI,false,0));
    assert(!hold_first_frame(500000,true,WAIT_WIFI,false,0));
    assert(!hold_first_frame(500000,false,UNAVAILABLE,false,0));
    assert(!hold_first_frame(500000,false,QUOTED,false,0));
    assert(!hold_first_frame(500000,false,STALE,false,0));
    assert(hold_first_frame(600000,false,QUOTED,true,200000));
    assert(!hold_first_frame(1600000,false,QUOTED,true,1000000));
    assert(!hold_first_frame(8000000,false,QUOTED,true,100));
    assert(end_display_group(0,6) && !end_display_group(3,5));
    assert(continuous_quotes(true,2,false,QUOTED));
    assert(!continuous_quotes(true,5,false,QUOTED));
    assert(!continuous_quotes(false,2,false,QUOTED));
    assert(!continuous_quotes(true,2,true,QUOTED));
    assert(!continuous_quotes(true,2,false,STALE));
    assert(!continuous_quotes(true,2,false,OFFLINE));
    assert(wait_for_display(2000000,2000000,180000000,false,false,false));
    assert(!wait_for_display(2000000,2000000,180000000,true,false,false));
    assert(wait_for_display(1999999,2000000,0,true,false,false));
    assert(!wait_for_display(1,2000000,180000000,false,true,false));
    assert(!wait_for_display(2000000,2000000,180000000,false,false,true));
    assert(!wait_for_display(500000,2000000,180000000,false,false,true));
    PageFilter pages={0};
    assert(settling(&pages,0,1,100000));
    assert(settling(&pages,0,2,200000));
    assert(settling(&pages,0,2,359999));
    assert(!settling(&pages,0,2,360000));
    assert(!settling(&pages,0,0,370000));
    faults(REF_PART,true);
    prepare(REF_FULL);
    draw(false,REF_FULL);
    for (int i=0;i<6;i++) {
        lose_ram();
        draw(false,REF_SKIP);
        assert(state.retained);
        image[i]^=1;
        draw(false,i<5 ? REF_PART : REF_FULL);
        assert(!state.retained && state.streak==(i+1)%6 && state.partial_load==state.streak);
        assert(!memcmp(old,image,RAM_BYTES) && !memcmp(bw,image,RAM_BYTES));
    }
    fail=calls+1;
    assert(refresh_idle(&state)==PANEL_IO && !state.retained);
    draw(false,REF_FULL);
    puts("PASS idle RAM loss, clean boundary, skipped identical image and failed sleep");
    prepare(REF_FULL);
    state.avoid_fast = state.continuous = state.sparse_live = true;
    draw(false,REF_FULL);
    int initial = updates;
    for (int i=0;i<450;i++) {
        image[i]^=0x80;
        draw(false,i%6==5 ? REF_FULL : REF_PART);
        assert(state.streak==(i+1)%6 && state.partial_load==state.streak);
        draw(false,REF_SKIP);
    }
    assert(updates-initial==450);
    for (int i=0;i<4;i++) {
        for (int k=0;k<800;k++) image[k]^=1;
        draw(false,i==3 ? REF_FULL : REF_PART);
    }
    assert(state.partial_load==0);
    for (int k=0;k<1001;k++) image[k]^=1;
    draw(false,REF_FULL);
    puts("PASS 450 changes, 450 repeats, adaptive cleanup, profile and pacing");
    const int points[]={79435,79406,79399};
    prepare(REF_FULL);
    state.avoid_fast = state.continuous = true;
    for (unsigned i=0;i<=4;i++) {
        Quote q = {79435,79435,79025,79025,"12/21 09:06:12","报价",points,3};
        desk_draw(i%4,&q,(Prefs){0,0,2,0});
        panel_pack(image,frame,false);
        state.page_change = i>0;
        if(i==1) lose_ram();
        size_t delta=0;
        for(int k=0;k<RAM_BYTES;k++) delta+=image[k]!=state.previous[k];
        bool cleanup = !i || delta>2000 || delta+state.partial_load>3000;
        RefreshJob j=draw(false,cleanup ? REF_FULL : REF_PART);
        printf("page %u %s changed=%zu load=%u\n",i%4,names[j.mode],j.changed,state.partial_load);
        assert(!memcmp(old,image,RAM_BYTES) && !memcmp(bw,image,RAM_BYTES));
    }
    for (unsigned m=0;m<4;m++) {
        prepare(REF_FULL);
        state.avoid_fast = true;
        state.sparse_live = true;
        Quote q = {79435,79435,79025,79025,"12/21 09:06:12","报价",points,3};
        desk_draw(m,&q,(Prefs){0,0,5,0});
        panel_pack(image,frame,false);
        draw(false,REF_FULL);
        draw(false,REF_SKIP);
        int start_count = updates;
        for (int i=0;i<5;i++) {
            q.buy=q.sell=79406-i;
            q.time="12/21 09:06:26";
            desk_draw(m,&q,(Prefs){0,0,5,0});
            panel_pack(image,frame,false);
            bool clean = end_display_group(state.streak,1+i);
            assert(clean == (i==4));
            draw(clean,clean ? REF_FULL : REF_PART);
            assert(!memcmp(old,image,RAM_BYTES) && !memcmp(bw,image,RAM_BYTES));
        }
        assert(updates-start_count==5 && !state.streak);
        assert(refresh_sleep(&state)==PANEL_OK);
        draw(false,REF_FULL);
        image[0]^=1;
        image[RAM_BYTES-1]^=1;
        assert(draw(false,REF_PART).changed==2);
        for(int i=0;i<RAM_BYTES;i++) image[i]^=0xff;
        draw(false,REF_FULL);
    }
    puts("PASS P9 startup, setup, timeout, 4 quote pages, sparse windows, cleanup and wake");
}
#endif

int main(void) {
    start();
    FILE *raw = NULL;
#ifdef _MSC_VER
    fopen_s(&raw, "build/p2.raw", "wb");
#else
    raw = fopen("build/p2.raw", "wb");
#endif
    assert(raw);
    RefreshMode expected[] = {REF_FULL, REF_SKIP, REF_PART, REF_PART, REF_PART,
                              REF_PART, REF_FAST, REF_FULL};
    for (int i = 0; i < DEMO_STEPS; ++i) {
        bool clean = refresh_demo(i, image);
        RefreshJob j = draw(clean, expected[i]);
        assert(fwrite(bw, 1, RAM_BYTES, raw) == RAM_BYTES);
        if (j.mode == REF_FAST) assert(refresh_sleep(&state) == PANEL_OK);
        printf("%d %s changed=%zu x=%d..%d y=%d..%d streak=%u\n",
               i+1, names[j.mode], j.changed, j.x0, j.x1, j.y0, j.y1, state.streak);
    }
    fclose(raw);
    assert(updates == 7 && preloads == 2 && !state.streak);
    assert(refresh_sleep(&state) == PANEL_OK && sleeps == 2);
    draw(false, REF_FULL);
    for (int i = 0; i < 5; ++i) {
        int offset = i == 0 ? 3999 : i-1;
        image[offset] ^= 0x80;
        RefreshJob j = draw(false, REF_PART);
        assert(j.changed == 1 && j.x0 == offset%16 && j.x1 == j.x0 &&
               j.y0 == offset/16 && j.y1 == j.y0);
    }
    draw(false, REF_SKIP);
    image[70] ^= 1;
    draw(false, REF_FULL);
    image[0] ^= 1;
    image[3999] ^= 0x80;
    draw(false, REF_FAST);
    image[42] ^= 2;
    draw(false, REF_FULL);
    state.avoid_fast = true;
    image[0] ^= 1;
    image[3999] ^= 0x80;
    draw(false, REF_FULL);
    // Representative P3 digits plus source seconds. Never use a fast waveform.
    Quote q = {79025,0,78613,0,"12/19 01:59:58","报价",NULL,0};
    render(0,&q);
    panel_pack(image,frame,false);
    draw(true, REF_FULL);
    draw(false, REF_SKIP);
    q.buy++;
    q.time = "12/19 02:00:00";
    render(0,&q);
    panel_pack(image,frame,false);
    RefreshJob digits = draw(false, REF_PART);
    printf("P3 digits + rollover PART changed=%zu x=%d..%d y=%d..%d\n",
           digits.changed,digits.x0,digits.x1,digits.y0,digits.y1);
    state.avoid_fast = false;
    faults(REF_FULL,false);
    faults(REF_PART,false);
    faults(REF_FAST,false);
    fail = calls+1;
    assert(refresh_sleep(&state) == PANEL_IO && !state.valid);
    puts("PASS P2 sequence, counters, rebase, exact RAM windows and sleep");
#ifdef CHECK_P9
    check_p9();
#endif
    return 0;
}

