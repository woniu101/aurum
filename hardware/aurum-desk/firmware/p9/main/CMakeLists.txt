set(common "../../main")
set(base "../../p3/main")
set(controls "../../p4/main")
idf_component_register(
    SRCS ../../p5/main/face.c ../../p5/main/settings.c ../../p5/main/portal.c ../../p6/main/discovery.c ../../p6/main/power.c ../../p6/main/policy.c ../../p7/main/update.c ../../p8/main/manage.c telemetry.c
         ${controls}/controls.c ${controls}/device.c ${controls}/live.c
         ${base}/market.c ${base}/network.c ${common}/bench.c ${common}/refresh.c
         ${common}/panel.c ${common}/ui.c ${common}/mono.c ${common}/glyphs.c
    INCLUDE_DIRS "." "../../p8/main" "../../p7/main" "../../p6/main" "../../p5/main" "${common}" "${base}" "${controls}"
    EMBED_TXTFILES "../../p7/main/setup.html"
    PRIV_REQUIRES esp_adc esp_timer esp_driver_gpio esp_driver_spi esp_driver_usb_serial_jtag
                  esp_wifi esp_event esp_netif esp_http_client esp_http_server mbedtls nvs_flash
                  esp_hw_support lwip app_update esp_app_format spi_flash esp_partition bootloader_support)
target_compile_definitions(${COMPONENT_LIB} PRIVATE DESK_P3=1 DESK_P4=1 DESK_P5=1 DESK_P6=1 DESK_P7=1 DESK_P8=1 DESK_P9=1)
target_compile_definitions(${COMPONENT_LIB} PRIVATE AURUM_C1_ADC=$<BOOL:${AURUM_C1_ADC}>)


