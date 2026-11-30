import sys
import time
import select
from machine import Pin, SPI, PWM
# Setup for MCP3008
spi = SPI(0, baudrate=1000000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(19), miso=Pin(16))