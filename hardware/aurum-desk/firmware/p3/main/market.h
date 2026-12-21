#pragma once
#include <stdbool.h>
#include <stdint.h>

#define CNCB_SKU "2045976593"
struct cJSON;
int price_cents(const struct cJSON *value);
typedef struct {
    int64_t source_ms;
    int buy, sell, previous, sell_previous;
} Price;
typedef enum { WAIT_WIFI, WAIT_TIME, UNAVAILABLE, OFFLINE, STALE, QUOTED } Status;
typedef struct { Price price; Status status; unsigned epoch; } Snapshot;
static inline bool quote_consistent(Price old,Price next) {
    return next.source_ms>old.source_ms || (next.source_ms==old.source_ms &&
        old.buy==next.buy && old.sell==next.sell && old.previous==next.previous &&
        old.sell_previous==next.sell_previous);
}

bool parse_quote(const char *json, int64_t now, Price *out);
bool parse_for_sku(const char *json, int64_t now, Price *out, const char *sku);
bool accept_price(Price *last, Price candidate);
bool redraw(const Snapshot *shown, const Snapshot *next);
Status quote_status(Price price, int64_t now, bool online, bool ok);
void live_run(uint8_t *image);
void network_start(void);
void network_task(void *queue);
