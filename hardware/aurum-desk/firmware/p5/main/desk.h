#pragma once
#include "controls.h"
#include "ui.h"
#ifdef DESK_P6
#include "policy.h"
#endif

enum { BANKS=6 };
typedef struct {
    uint8_t bank, sell;
    uint16_t poll, rotate;
} Prefs;
typedef struct {
    uint8_t ssid[32], password[64];
} WifiPair;
typedef struct {
    Prefs prefs;
    unsigned mode;
    WifiPair wifi;
    bool change_wifi;
#ifdef DESK_P6
    Energy energy;
#endif
} Submission;
typedef struct {
    char ssid[16], pass[13];
} Hotspot;

const char *bank_sku(unsigned i);
const char *bank_label(unsigned i);
bool prefs_ok(Prefs p);
bool parse_settings(const char *body, Submission *out);
void desk_draw(unsigned mode, const Quote *q, Prefs p);
void setup_draw(const Hotspot *ap, bool testing);
void set_mode(unsigned mode);
void portal_init(void);
void portal_service(bool open, bool saved, bool testing);
bool portal_screen(Hotspot *ap, bool *testing);
bool portal_take(Submission *s);
void portal_result(bool success);
Prefs preferences(void);
#ifdef DESK_P9
unsigned quote_epoch(Prefs *out);
void activate_settings(const Submission *s);
#endif
bool apply_settings(const Submission *s);
void portal_cancel(void);
bool cancel_requested(void);
