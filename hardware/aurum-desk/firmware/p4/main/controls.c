#include "controls.h"
#include "cJSON.h"
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <stdlib.h>

Action keys_update(Keys *s, unsigned raw, uint32_t ms) {
    if (raw != s->raw) {
        s->changed = ms;
        s->raw = raw;
    }
    if (ms - s->changed < 30) return NONE;
    if (!s->armed) {
        s->armed = !raw; // ignore any switch held through reset
        return NONE;
    }
    if (raw != s->stable) {
        s->stable = raw;
        if (!raw) {
            unsigned press = s->pressed;
            s->pressed = 0;
            if (s->consumed) {
                s->consumed = false;
                return NONE;
            }
            if (press == MODE_DOWN) return NEXT_MODE;
            if (press == SYNC_DOWN) return REQUEST_PRICE;
            return NONE;
        }
        s->pressed |= raw;
        s->since = ms;
    }
    if (!s->consumed && ms - s->since >= 4000 &&
        (raw == (MODE_DOWN | SYNC_DOWN) || raw == BOOT_DOWN)) {
        s->consumed = true;
        return OPEN_SETUP;
    }
    return NONE;
}

bool mode_redraw(unsigned mode, const Snapshot *old, const Snapshot *next) {
    return redraw(old, next) || (mode == 2 && (old->price.sell != next->price.sell ||
           old->price.sell_previous != next->price.sell_previous));
}

void push_point(Series *s, int64_t stamp, int price) {
    int64_t minute = stamp / 60000;
    if (minute < s->minute || !price) return;
    if (minute > s->minute + 1) s->count = 0; // no line across missing intervals
    if (!s->count || minute != s->minute) {
        if (s->count == HISTORY) {
            memmove(s->prices, s->prices + 1, (HISTORY-1)*sizeof(int));
            --s->count;
        }
        ++s->count;
    }
    s->minute = minute;
    s->prices[s->count - 1] = price;
}

// Keep the most recent 120 complete/active source minutes. Validate one flat
// row at a time, then the outer response, without allocating a day-sized DOM.
void chart_begin(Chart *c, int64_t source) {
    memset(c, 0, sizeof(*c));
    c->day = (source + 28800000) / 86400000;
    c->last = source;
}

static bool row(Chart *c) {
    c->item[c->n] = 0;
    cJSON *obj = cJSON_ParseWithOpts(c->item, NULL, true);
    const char *ts = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(obj,"goldPriceTime"));
    cJSON *value = cJSON_GetObjectItemCaseSensitive(obj,"goldPrice");
    time_t midnight = c->day * 86400;
    struct tm date;
#ifdef _WIN32
    gmtime_s(&date, &midnight);
#else
    gmtime_r(&midnight, &date);
#endif
    char prefix[16];
    strftime(prefix, sizeof prefix, "%Y-%m-%d ", &date);
    int h, m, s;
    bool ok = ts && strlen(ts) == 19 && !strncmp(ts, prefix, 11) &&
              sscanf(ts+11, "%2d:%2d:%2d", &h, &m, &s) == 3 &&
              h>=0 && h<24 && m>=0 && m<60 && s>=0 && s<60;
    int price = price_cents(value);
    if (ok && price) {
        int64_t stamp = (midnight + h*3600 + m*60 + s - 28800) * 1000;
        if (stamp <= c->last && stamp/60000 >= c->series.minute)
            push_point(&c->series, stamp, price);
    }
    cJSON_Delete(obj);
    return ok && price;
}

bool chart_feed(Chart *c, const char *data, size_t len) {
    for (size_t i=0; i<len; ++i) {
        char ch = data[i];
        if (!ch || ++c->bytes > 320000) goto fail;
        switch (c->phase) {
        case HEADER:
        case TAIL:
            if (c->head >= sizeof(c->envelope)-1) goto fail;
            c->envelope[c->head++] = ch;
            if (c->phase == HEADER && ch == '[') c->phase = BEGIN_ROW;
            break;
        case BEGIN_ROW:
        case AFTER_ROW:
            if (strchr(" \r\n\t",ch)) break;
            if (c->phase == BEGIN_ROW && ch == '{') {
                c->n = 1;
                c->item[0] = ch;
                c->phase = ROW;
            } else if (c->phase == AFTER_ROW && ch == ',') c->phase = BEGIN_ROW;
            else if (c->phase == AFTER_ROW && ch == ']') {
                if (c->head >= sizeof(c->envelope)-1) goto fail;
                c->envelope[c->head++] = ch;
                c->phase = TAIL;
            } else goto fail;
            break;
        case ROW:
            if (c->n >= sizeof(c->item)-1) goto fail;
            c->item[c->n++] = ch;
            if (c->escaped) c->escaped = false;
            else if (ch == '\\' && c->quoted) c->escaped = true;
            else if (ch == '"') c->quoted = !c->quoted;
            else if (!c->quoted && ch == '}') {
                if (!row(c)) goto fail;
                c->phase = AFTER_ROW;
            }
            break;
        default: goto fail;
        }
    }
    return true;
fail:
    c->phase = INVALID;
    return false;
}

bool chart_finish(Chart *c) {
    if (c->phase != TAIL || c->series.count < 2 ||
        c->series.minute != c->last/60000) return false;
    cJSON *root = cJSON_ParseWithOpts(c->envelope, NULL, true);
    cJSON *r = cJSON_GetObjectItemCaseSensitive(root, "resultData");
    cJSON *d = cJSON_GetObjectItemCaseSensitive(r,"data");
    const char *code = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(r,"code"));
    bool ok = cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(root,"success")) &&
              cJSON_GetNumberValue(cJSON_GetObjectItemCaseSensitive(root,"resultCode")) == 0 &&
              code && !strcmp(code,"00000000") &&
              cJSON_IsArray(cJSON_GetObjectItemCaseSensitive(d,"dataList"));
    cJSON_Delete(root);
    return ok;
}
