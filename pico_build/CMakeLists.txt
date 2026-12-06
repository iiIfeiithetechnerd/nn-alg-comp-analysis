cmake_minimum_required(VERSION 3.13)
include(pico_sdk_import.cmake)

project(pico_build C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

add_executable(pico_load_dump main.c)

target_link_libraries(pico_load_dump pico_stdlib hardware_spi hardware_pwm)

pico_enable_stdio_usb(pico_load_dump 1)
pico_enable_stdio_uart(pico_load_dump 0)

pico_add_extra_outputs(pico_load_dump)