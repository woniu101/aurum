#pragma once
#include "esp_http_server.h"
void manage_start(void);
void manage_address(uint32_t address);
esp_err_t manage_link(httpd_req_t *r);
unsigned selected_mode(void);
bool manage_restarting(void);
