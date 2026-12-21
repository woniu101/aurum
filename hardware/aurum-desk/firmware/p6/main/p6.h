#pragma once
#include "policy.h"
#include "esp_http_server.h"
#include "esp_netif.h"
#include "nvs.h"
#include <stdatomic.h>

void discovery_init(esp_netif_t *ap);
bool portal_pending(void);
void discovery_start(void);
void discovery_end(void);
void discovery_step(bool testing);
void scan_clear(void);
esp_err_t scan_api(httpd_req_t *r);
esp_err_t landing(httpd_req_t *r);
unsigned setup_view(void);
void setup_flip(void);
extern atomic_int problem;
extern atomic_int disconnect_code;
void energy_init(void);
Energy energy(void);
void energy_request(Energy p);
bool on_battery(void);
bool wake_mode_key(void);
bool wake_setup_keys(void);
void power_step(void);
void power_test(void);
bool nap_due(bool finished);
void sleep_now(void);
