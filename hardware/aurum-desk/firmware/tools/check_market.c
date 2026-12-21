#include "market.h"
#include "ui.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

#define BODY(sku,price,ts) "{\"success\":true,\"resultCode\":0,\"resultData\":{\"code\":\"00000000\",\"data\":{" \
    "\"productSku\":\"" sku "\",\"time\":" ts ",\"buyPrice\":" price ",\"sellPrice\":789.20," \
    "\"yesterdayPrice\":\"786.13\",\"sellYesterdayPrice\":\"785.13\"}}}"

int main(void) {
    const int64_t now = 1797616798000LL;
    Price p = {0}, last = {0};
    assert(parse_quote(BODY(CNCB_SKU, "\"790.25\"", "\"1797616798000\""), now, &p));
    assert(p.buy == 79025 && p.previous == 78613 && p.sell == 78920);
    assert(accept_price(&last, p));
    assert(!accept_price(&last, p));
    assert(quote_consistent(last,p));
    Price conflict=p;
    conflict.sell_previous++;
    assert(!quote_consistent(last,conflict));
    p.source_ms--;
    assert(!quote_consistent(last,p));
    assert(!accept_price(&last, p));
    assert(last.source_ms == now);
    assert(!parse_quote(BODY("other","750","1797616798000"),now,&p));
    assert(parse_for_sku(BODY("2005453243","750","1797616798000"),now,&p,"2005453243"));
    assert(!parse_for_sku(BODY(CNCB_SKU,"750","1797616798000"),now,&p,"2005453243"));
    assert(!parse_quote(BODY(CNCB_SKU,"\"0\"","1797616798000"),now,&p));
    assert(!parse_quote(BODY(CNCB_SKU,"\"NaN\"","1797616798000"),now,&p));
    assert(!parse_quote(BODY(CNCB_SKU,"750","1797616828001"),now,&p));
    assert(!parse_quote(BODY(CNCB_SKU,"750","1797616798"),now,&p));
    assert(!parse_quote("{\"success\":false}",now,&p));
    assert(!parse_quote("{",now,&p));
    assert(quote_status(last,now+120000,true,true)==QUOTED);
    assert(quote_status(last,now+120001,true,true)==STALE);
    assert(quote_status(last,now,false,true)==OFFLINE);
    assert(quote_status(last,now,true,false)==OFFLINE);
    Snapshot a = {last,QUOTED}, b = a;
    b.price.source_ms++;
    assert(!redraw(&a,&b));
    b.price.source_ms = a.price.source_ms + 120000;
    assert(redraw(&a,&b));
    b.price.source_ms = a.price.source_ms;
    b.status=OFFLINE;
    assert(redraw(&a,&b));
    b.status=QUOTED;
    b.price.buy++;
    assert(redraw(&a,&b));
    const char *states[]={"等待联网","校时中","获取失败","离线旧报价","过期","报价"};
    for (unsigned i=0; i<sizeof(states)/sizeof(states[0]); i++) {
        Quote q = {79025,0,78613,0,"12/19 01:59:58", states[i],NULL,0};
        render(0,&q);
        const char *s = q.time, *t = q.status;
        int w=0;
        while (*s) w+=next(16,&s)->w;
        while (*t) w+=next(16,&t)->w;
        assert(w+8<=236);
    }
    puts("PASS P3 quote validation, freshness, deduplication and footer fit");
}
