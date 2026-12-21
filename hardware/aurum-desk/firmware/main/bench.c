#include "panel.h"
#ifdef DESK_P7
#include "update.h"
#endif
#include "ui.h"
#ifdef DESK_P3
#include "market.h"
#endif
#ifdef DESK_P2
#include "refresh.h"
#endif
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "esp_check.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#if !CONFIG_IDF_TARGET_ESP32C3 || !CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
#error "Use ESP32-C3 with native USB Serial/JTAG console (GPIO20/21 belong to the panel)"
#endif

static const char *tag = "desk";
static spi_device_handle_t screen;
static uint8_t image[RAM_BYTES] __attribute__((aligned(4)));

static void delay_ms(unsigned ms) {
    vTaskDelay(pdMS_TO_TICKS(ms) + 1);
}

bool panel_tx(bool data, const uint8_t *p, size_t n) {
    if (gpio_set_level(EPD_DC, data) != ESP_OK) return false;
    spi_transaction_t t = {.length = n * 8, .tx_buffer = p};
    return spi_device_polling_transmit(screen, &t) == ESP_OK;
}

PanelResult panel_wait(const char *stage, bool require_pulse) {
    int64_t start_us = esp_timer_get_time();
    bool seen = false;
    for (;;) {
        int busy = gpio_get_level(EPD_BUSY);
        int ms = (int)((esp_timer_get_time() - start_us) / 1000);
        if (busy) seen = true;
        if (!busy && ms >= 30 && (!require_pulse || seen)) {
            ESP_LOGI(tag, "%s ready after %d ms, high_seen=%d", stage, ms, seen);
            return PANEL_OK;
        }
        if (ms >= (require_pulse ? 12000 : 2500)) {
            ESP_LOGE(tag, "%s timeout, BUSY=%d, high_seen=%d", stage, busy, seen);
            return seen ? PANEL_BUSY_HIGH : PANEL_NO_PULSE;
        }
        vTaskDelay(1);
    }
}

static esp_err_t init_bus(void) {
    gpio_config_t outputs = {
        .pin_bit_mask = (1ULL << EPD_RST) | (1ULL << EPD_DC),
        .mode = GPIO_MODE_OUTPUT
    };
    gpio_config_t input = {.pin_bit_mask = 1ULL << EPD_BUSY, .mode = GPIO_MODE_INPUT,
                           .pull_up_en = GPIO_PULLUP_ENABLE};
    ESP_RETURN_ON_ERROR(gpio_config(&input), tag, "BUSY");
    ESP_RETURN_ON_ERROR(gpio_config(&outputs), tag, "control pins");
    // Keep CS idle until SPI takes sole ownership of its output.
    ESP_RETURN_ON_ERROR(gpio_pullup_en(EPD_CS), tag, "CS pull-up");
    gpio_set_level(EPD_RST, 1);
    const spi_bus_config_t bus = {
        .mosi_io_num = EPD_MOSI, .miso_io_num = -1, .sclk_io_num = EPD_SCLK,
        .quadwp_io_num = -1, .quadhd_io_num = -1, .max_transfer_sz = RAM_BYTES
    };
    const spi_device_interface_config_t device = {
        .clock_speed_hz = 1000000, .mode = 0, .spics_io_num = EPD_CS, .queue_size = 1
    };
    ESP_RETURN_ON_ERROR(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO), tag, "SPI2");
    return spi_bus_add_device(SPI2_HOST, &device, &screen);
}

void panel_reset(void) {
    delay_ms(20);
    gpio_set_level(EPD_RST, 0);
    delay_ms(10);
    gpio_set_level(EPD_RST, 1);
}

#ifdef DESK_P2
static PanelResult run_sequence(void) {
    static RefreshState state;
    static const char *const names[] = {"SKIP", "FULL", "PART", "FAST"};
    ESP_LOGI(tag, "P2 one sequence: baseline, skip, 4 partial, fast, clean");
    for (unsigned step = 0; step < DEMO_STEPS; ++step) {
        bool clean = refresh_demo(step, image);
        RefreshJob job;
        int64_t before = esp_timer_get_time();
        PanelResult result = refresh_frame(&state, image, clean, &job);
        int ms = (int)((esp_timer_get_time() - before) / 1000);
        ESP_LOGI(tag, "P2 %u/%u %s diff=%u Xbytes=%d..%d Y=%d..%d streak=%u total_ms=%d result=%d",
                 step+1, (unsigned)DEMO_STEPS, names[job.mode], (unsigned)job.changed,
                 job.x0, job.x1, job.y0, job.y1, state.streak, ms, (int)result);
        if (result != PANEL_OK) return result;
        if (job.mode == REF_FAST) {
            // End the fast profile before the six-second visual comparison pause.
            result = refresh_sleep(&state);
            if (result != PANEL_OK) return result;
            delay_ms(6000);
        } else if (job.mode != REF_SKIP && !clean) {
            delay_ms(3000);
        }
    }
    PanelResult r = refresh_sleep(&state);
    delay_ms(100);
    return r;
}
#endif

void app_main(void) {
    delay_ms(1800);
#ifdef DESK_P7
#ifdef DESK_P9
    ESP_LOGI(tag, "P9 GDEY0213B74 / Aurum Desk");
#elif defined(DESK_P8)
    ESP_LOGI(tag, "P8 GDEY0213B74 / Aurum Desk");
#else
    ESP_LOGI(tag, "P7 GDEY0213B74 / Aurum Desk");
#endif
    update_boot();
#elif defined(DESK_P6)
    ESP_LOGI(tag, "P6 GDEY0213B74 / Aurum Desk");
#elif defined(DESK_P5)
    ESP_LOGI(tag, "P5 GDEY0213B74 / Aurum Desk");
#elif defined(DESK_P4)
    ESP_LOGI(tag, "P4 GDEY0213B74 / USB / CNCB");
#elif defined(DESK_P3)
    ESP_LOGI(tag, "P3 GDEY0213B74 / USB / CNCB");
#else
    ESP_LOGI(tag, "GDEY0213B74 DEMO / BUSY20 RST10 DC21 CS2 SCK6 SDI7 / 3V3");
#endif
    if (init_bus() != ESP_OK) {
        ESP_LOGE(tag, "SPI setup failed");
        return;
    }
    start();
#ifdef DESK_P3
    live_run(image);
#else
#ifdef DESK_P2
    PanelResult r = run_sequence();
#else
    panel_demo(image);
    panel_reset();
    PanelResult r = panel_show(image);
#endif
    if (r == PANEL_OK) {
#ifdef DESK_P2
        ESP_LOGI(tag, "P2 complete, panel sleep command sent. Compare last two images.");
#else
        accepted(0, plan(0));
        ESP_LOGI(tag, "DEMO complete, panel sleep command sent. Check border and top-left bar.");
#endif
    } else {
        const char *why = r == PANEL_BUSY_HIGH ? "BUSY high: check RX/20, 3V3, GND, RST and FPC" :
                          r == PANEL_NO_PULSE ? "no BUSY pulse: check RX/20, CS, DC, SCK, SDI and FPC" :
                          "SPI write failed";
        ESP_LOGE(tag, "%s. No retry. Disconnect USB before rewiring.", why);
    }
#endif
}
