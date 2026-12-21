#include "market.h"
#include "cJSON.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

#define field cJSON_GetObjectItemCaseSensitive
static bool exact(cJSON *v, const char *s) {
    return cJSON_IsString(v) && !strcmp(v->valuestring, s);
}

// The API sends decimal strings and occasionally JSON numbers.
static double decimal(const cJSON *v) {
    if (cJSON_IsNumber(v)) return v->valuedouble;
    if (!cJSON_IsString(v)) return -1;
    const char *s = v->valuestring;
    if (!*s || strspn(s, "0123456789.") != strlen(s)) return -1;
    char *end;
    double x = strtod(s, &end);
    return *end ? -1 : x;
}
int price_cents(const cJSON *v) {
    double x = decimal(v);
    return x > 0 && x <= 1000000 ? (int)(x * 100 + .5) : 0;
}
bool parse_quote(const char *json, int64_t now, Price *out) {
    return parse_for_sku(json,now,out,CNCB_SKU);
}
bool parse_for_sku(const char *json, int64_t now, Price *out,const char *sku) {
    if (!json || !out || strstr(json, "\\u0000")) return false;
    cJSON *root = cJSON_ParseWithOpts(json, NULL, true);
    if (!root) return false;
    cJSON *rc = field(root, "resultCode"), *r = field(root, "resultData");
    cJSON *d = field(r, "data");
    double t = decimal(field(d, "time"));
    Price p = {
        .buy = price_cents(field(d, "buyPrice")), .sell = price_cents(field(d, "sellPrice")),
        .previous = price_cents(field(d, "yesterdayPrice")),
        .sell_previous = price_cents(field(d, "sellYesterdayPrice"))
    };
    bool ok = cJSON_IsTrue(field(root, "success")) && cJSON_IsNumber(rc) &&
              rc->valuedouble == 0 && exact(field(r, "code"), "00000000") &&
              exact(field(d, "productSku"), sku) && t >= 1500000000000.0 &&
              t <= (double)now + 30000 && floor(t) == t &&
              p.buy && p.sell && p.previous && p.sell_previous;
    cJSON_Delete(root);
    if (ok) {
        p.source_ms = (int64_t)t;
        *out = p;
    }
    return ok;
}

bool accept_price(Price *last, Price candidate) {
    if (candidate.source_ms <= last->source_ms) return false;
    *last = candidate;
    return true;
}

Status quote_status(Price price, int64_t now, bool online, bool ok) {
    if (!price.source_ms) return online ? UNAVAILABLE : WAIT_WIFI;
    if (!online || !ok) return OFFLINE;
    if (now - price.source_ms > 120000 || price.source_ms > now + 30000) return STALE;
    return QUOTED;
}

bool redraw(const Snapshot *shown, const Snapshot *next) {
    // Never advance an unchanged screen just to animate seconds.
    return shown->status != next->status || shown->price.buy != next->price.buy ||
           shown->price.previous != next->price.previous ||
           (next->status == STALE && shown->price.source_ms != next->price.source_ms) ||
           (next->status == QUOTED && next->price.source_ms - shown->price.source_ms >= 120000);
}
