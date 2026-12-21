set(common "../../main")
set(base "../../p3/main")
idf_component_register(
    SRCS controls.c device.c live.c ${base}/market.c ${base}/network.c
         ${common}/bench.c ${common}/refresh.c ${common}/panel.c
         ${common}/ui.c ${common}/mono.c ${common}/glyphs.c
    INCLUDE_DIRS "." "${common}" "${base}"
    PRIV_REQUIRES esp_timer esp_driver_gpio esp_driver_spi esp_driver_usb_serial_jtag
                  esp_wifi esp_event esp_netif esp_http_client mbedtls nvs_flash)
target_compile_definitions(${COMPONENT_LIB} PRIVATE DESK_P3=1 DESK_P4=1)
