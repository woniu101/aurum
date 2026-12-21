#include "controls.h"
#include "ui.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static void buttons(void) {
    Keys k={0};
    assert(keys_update(&k,4,0)==NONE);
    assert(keys_update(&k,4,5050)==NONE);
    assert(keys_update(&k,0,5070)==NONE);
    assert(keys_update(&k,0,5120)==NONE);
    assert(k.armed);
    for (unsigned i=1; i<=4; ++i) {
        unsigned t=6000*i;
        keys_update(&k,i,t);
        keys_update(&k,0,t+10);
        keys_update(&k,i,t+20);
        assert(keys_update(&k,i,t+52)==NONE);
        assert(keys_update(&k,i,t+4049)==NONE);
        assert(keys_update(&k,i,t+4052)==(i>=3 ? OPEN_SETUP : NONE));
        assert(keys_update(&k,i,t+4100)==NONE);
        keys_update(&k,0,t+4200);
        assert(keys_update(&k,0,t+4240)==(i==1?NEXT_MODE:i==2?REQUEST_PRICE:NONE));
    }
    unsigned seq[]={1,3,2,0};
    for (unsigned i=0; i<4; i++) {
        keys_update(&k,seq[i],30000+i*100);
        assert(keys_update(&k,seq[i],30040+i*100)==NONE);
    }
    Snapshot a={.price={.buy=79025,.sell=78900},.status=STALE}, b=a;
    b.price.sell++;
    assert(!mode_redraw(0,&a,&b) && mode_redraw(2,&a,&b));
}
int main(int argc, char **argv) {
    buttons();
    Series points={0};
    for (int i=1;i<=130;i++) push_point(&points,(int64_t)i*60000, i);
    assert(points.count==120 && points.prices[0]==11);
    push_point(&points,130*60000+1, 900);
    assert(points.prices[119]==900);
    push_point(&points,132*60000, 1);
    assert(points.count==1);
    static char payload[320000];
    size_t n=0;
    if (argc > 1) {
        FILE *in=fopen(argv[1],"rb");
        assert(in);
        n=fread(payload,1,sizeof(payload),in);
        fclose(in);
    } else {
        n += snprintf(payload,sizeof(payload),"{\"resultData\":{\"code\":\"00000000\",\"data\":{\"dataList\":[");
        for (int i=0; i<120; i++)
            n += snprintf(payload+n,sizeof(payload)-n,
                "%s{\"goldPriceTime\":\"2026-12-19 %02d:%02d:00\",\"goldPrice\":\"790.25\"}",
                i ? "," : "",i/60,i%60);
        n += snprintf(payload+n,sizeof(payload)-n,"]}},\"success\":true,\"resultCode\":0}");
    }
    Chart c;
    for (int size=1;size<2049;size*=2) {
        chart_begin(&c,1797616798000LL);
        for (size_t i=0;i<n;i+=size)
            assert(chart_feed(&c,payload+i,n-i>size?size:n-i));
        assert(chart_finish(&c));
        assert(c.series.count==120 && c.series.prices[119]==79025);
    }
    Quote q={79025,79025,78613,78613,"12/19 01:59:58","过期",c.series.prices,c.series.count};
    for (int m=0;m<4;m++) render(m,&q);
    q.status="配网中";
    render(0,&q);
    chart_begin(&c,1797616798000LL);
    assert(chart_feed(&c,payload,n-8) && !chart_finish(&c));
    chart_begin(&c,1797616798000LL+86400000);
    assert(!chart_feed(&c,payload,n));
    puts("PASS P4 GPIO gestures, mode diff, trend feed boundaries 1..2048, truncated history, wrong date, four pages");
}
