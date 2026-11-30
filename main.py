import sys
import time
import select
from machine import Pin, SPI, PWM # pyright: ignore[reportMissingImports]

# Setup for MCP3008
spi = SPI(0, baudrate=1000000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(19), miso=Pin(16))
cs = Pin(17, Pin.OUT, value=1)

# PWM setup for load control
pwm = PWM(Pin(15))
pwm.freq(1000)  # Makes the frequency 1kHz

DIVIDER_RATIO = 25.0     
V_REF = 3.3
MAX_SAFE_VOLTS = 80.0    
TIMEOUT_MS = 500        
SAFE_DUMP_DUTY = 1.0     

def read_mcp3008(channel=0):
    # Start bit (1), single-ended (1), channel (3 bits), padded to 3 bytes
    cmd = bytearray([0x01, (0x08 | channel) << 4, 0x00])
    buf = bytearray(3)
    cs.value(0)
    spi.write_readinto(cmd, buf)
    cs.value(1)
    # Extract 10-bit integer (0-1023)
    raw = ((buf[1] & 0x03) << 8) | buf[2]
    return raw

def set_duty(duty_fraction):
    duty_fraction = max(0.0, min(1.0, duty_fraction))
    pwm.duty_u16(int(duty_fraction * 65535))

current_duty = 0.5
set_duty(current_duty)
last_cmd_time = time.ticks_ms()
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)

while True:
    now = time.ticks_ms()
    
    # Read CH0 (Turbine Voltage) and CH1 (Dump Load Current) from MCP3008
    raw_v = read_mcp3008(0)
    v_ch0 = (raw_v / 1023.0) * V_REF
    v_turbine = v_ch0 * DIVIDER_RATIO
    
    d_current = (read_mcp3008(1) / 1023.0) * V_REF

    # HARDWARE FAILSAFE CHECK
    if v_turbine > MAX_SAFE_VOLTS or time.ticks_diff(now, last_cmd_time) > TIMEOUT_MS:
        current_duty = SAFE_DUMP_DUTY
        set_duty(current_duty)
        status = "FAILSAFE"
    else:
        status = "OK"

    # Send telemetry line to Raspberry Pi over USB Serial
    print(f"{now},{v_turbine:.4f},{d_current:.4f},{current_duty:.4f},{status}")

    # check for incoming duty cycle command from Pi
    if poll.poll(0):
        line = sys.stdin.readline().strip()
        if line:
            try:
                new_duty = float(line)
                if status == "OK":
                    current_duty = max(0.0, min(1.0, new_duty))
                    set_duty(current_duty)
                last_cmd_time = now
            except ValueError:
                pass

    time.sleep_ms(50)  # This is a 20 Hz control loop