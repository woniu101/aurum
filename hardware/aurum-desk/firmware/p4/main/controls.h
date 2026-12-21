#pragma once
#include "market.h"
#include <stddef.h>

#define BTN_MODE 0
#define BTN_SYNC 1
#define BTN_BOOT 9
enum { MODE_DOWN = 1, SYNC_DOWN = 2, BOOT_DOWN = 4 };
typedef enum { NONE, NEXT_MODE, REQUEST_PRICE, OPEN_SETUP } Action;
typedef struct {
    unsigned raw, stable, pressed;
    uint32_t changed, since;
    bool armed, consumed;
} Keys;
Action keys_update(Keys *s, unsigned raw, uint32_t ms);

enum { HISTORY = 120 };
typedef struct {
    unsigned epoch;
    int prices[HISTORY];
    unsigned count;
    int64_t minute;
} Series;
void push_point(Series *s, int64_t stamp, int price);
typedef struct {
    Series series;
    int64_t day, last;
    unsigned bytes, n, head;
    char envelope[768], item[384];
    enum { HEADER, BEGIN_ROW, ROW, AFTER_ROW, TAIL, INVALID } phase;
    bool quoted, escaped;
} Chart;
void chart_begin(Chart *c, int64_t source);
bool chart_feed(Chart *c, const char *data, size_t len);
bool chart_finish(Chart *c);
bool mode_redraw(unsigned mode, const Snapshot *old, const Snapshot *next);

void controls_start(void);
void command(Action a);
unsigned current_mode(void);
#ifdef DESK_P9
unsigned page_requests(void);
void remote_page(unsigned page);
#endif
bool take_setup(void);
bool take_refresh(void);
void save_mode(unsigned mode);
void set_pairing(bool open);
bool pairing(void);
void share_series(const Series *s);
bool copy_series(Series *s);
