#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// C1.4 U1 GPIO numbers, also exposed on the C3 SuperMini header.
#define EPD_BUSY 20
#define EPD_RST  10
#define EPD_DC   21
#define EPD_CS    2
#define EPD_SCLK  6
#define EPD_MOSI  7

enum { RAM_STRIDE = 16, RAM_ROWS = 250, RAM_BYTES = RAM_STRIDE * RAM_ROWS };
typedef enum { PANEL_OK, PANEL_IO, PANEL_BUSY_HIGH, PANEL_NO_PULSE } PanelResult;
void panel_demo(uint8_t *image);
void panel_pack(uint8_t *dst, const uint8_t *src, bool inverted_mount);
bool panel_reg(uint8_t command, const uint8_t *data, size_t n);
PanelResult panel_load_planes(const uint8_t *pixels);
PanelResult panel_base(const uint8_t *pixels);
PanelResult panel_show(const uint8_t *pixels);

// Platform functions. SPI mode 0, MSB first. High BUSY means wait.
bool panel_tx(bool data, const uint8_t *p, size_t n);
PanelResult panel_wait(const char *stage, bool require_pulse);
