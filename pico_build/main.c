#include <stdio.h>
#include <stdlib.h>
#include "pico/stdlib.h"
#include "hardware/spi.h"
#include "hardware/pwm.h"

#define SPI_PORT spi0
#define PIN_MISO 16
#define PIN_CS   17
#define PIN_SCK  18
#define PIN_MOSI 19
#define PIN_PWM  15

#define DIVIDER_RATIO  25.0f
#define V_REF          3.3f
#define MAX_SAFE_VOLTS 80.0f
#define TIMEOUT_MS     500
#define SAFE_DUMP_DUTY 1.0f

static uint pwm_slice;
static uint pwm_channel;
static uint32_t pwm_wrap;

uint16_t read_mcp3008(uint8_t channel) {
    uint8_t cmd[3] = {0x01, (uint8_t)((0x08 | channel) << 4), 0x00};
    uint8_t buf[3] = {0, 0, 0};

    gpio_put(PIN_CS, 0);
    spi_write_read_blocking(SPI_PORT, cmd, buf, 3);
    gpio_put(PIN_CS, 1);

    return ((buf[1] & 0x03) << 8) | buf[2];
}

void set_duty(float duty_fraction) {
    if (duty_fraction < 0.0f) duty_fraction = 0.0f;
    if (duty_fraction > 1.0f) duty_fraction = 1.0f;
    uint16_t level = (uint16_t)(duty_fraction * (float)pwm_wrap);
    pwm_set_chan_level(pwm_slice, pwm_channel, level);
}

int main() {
    stdio_init_all();

    spi_init(SPI_PORT, 1000 * 1000);
    spi_set_format(SPI_PORT, 8, SPI_CPOL_0, SPI_CPHA_0, SPI_MSB_FIRST);
    gpio_set_function(PIN_MISO, GPIO_FUNC_SPI);
    gpio_set_function(PIN_SCK,  GPIO_FUNC_SPI);
    gpio_set_function(PIN_MOSI, GPIO_FUNC_SPI);

    gpio_init(PIN_CS);
    gpio_set_dir(PIN_CS, GPIO_OUT);
    gpio_put(PIN_CS, 1);

    gpio_set_function(PIN_PWM, GPIO_FUNC_PWM);
    pwm_slice = pwm_gpio_to_slice_num(PIN_PWM);
    pwm_channel = pwm_gpio_to_channel(PIN_PWM);
    pwm_wrap = 999;

    pwm_config config = pwm_get_default_config();
    pwm_config_set_clkdiv(&config, 125.0f);
    pwm_config_set_wrap(&config, pwm_wrap);
    pwm_init(pwm_slice, &config, true);

    float current_duty = 0.5f;
    set_duty(current_duty);

    uint32_t last_cmd_time = to_ms_since_boot(get_absolute_time());
    char line_buf[64];
    int line_idx = 0;

    while (true) {
        uint32_t now = to_ms_since_boot(get_absolute_time());

        uint16_t raw_v = read_mcp3008(0);
        float v_ch0 = ((float)raw_v / 1023.0f) * V_REF;
        float v_turbine = v_ch0 * DIVIDER_RATIO;

        float d_current = ((float)read_mcp3008(1) / 1023.0f) * V_REF;

        const char *status;
        if (v_turbine > MAX_SAFE_VOLTS || (now - last_cmd_time) > TIMEOUT_MS) {
            current_duty = SAFE_DUMP_DUTY;
            set_duty(current_duty);
            status = "FAILSAFE";
        } else {
            status = "OK";
        }

        printf("%lu,%.4f,%.4f,%.4f,%s\n",
               (unsigned long)now, v_turbine, d_current, current_duty, status);

        int c;
        while ((c = getchar_timeout_us(0)) != PICO_ERROR_TIMEOUT) {
            if (c == '\n' || c == '\r') {
                if (line_idx > 0) {
                    line_buf[line_idx] = '\0';
                    char *endptr;
                    float new_duty = strtof(line_buf, &endptr);
                    if (endptr != line_buf) {
                        if (status[0] == 'O') { // "OK"
                            if (new_duty < 0.0f) new_duty = 0.0f;
                            if (new_duty > 1.0f) new_duty = 1.0f;
                            current_duty = new_duty;
                            set_duty(current_duty);
                        }
                        last_cmd_time = now;
                    }
                    line_idx = 0;
                }
            } else if (line_idx < (int)(sizeof(line_buf) - 1)) {
                line_buf[line_idx++] = (char)c;
            }
        }

        if (status[0] == 'O') { 
            gpio_put(LED_PIN, led_state);
        } else {
            led_state = !led_state;
            gpio_put(LED_PIN, led_state);
        }

        sleep_ms(50); 
    }
}
