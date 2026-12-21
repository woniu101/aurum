#pragma once
#include "esp_http_server.h"
void update_boot(void);
void update_panel_ok(void);
bool update_pending(void);
bool update_busy(void);
bool update_power_ok(void);
esp_err_t update_upload(httpd_req_t *r);
esp_err_t update_info(httpd_req_t *r);
void update_usb(const char *request);
#ifdef DESK_P9
bool update_remote(const char *ticket,const char *digest);
#endif
bool update_service(bool online);
