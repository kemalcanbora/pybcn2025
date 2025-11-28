from machine import Pin, ADC
import time
from ble import send_to_server

ldr = ADC(Pin(34))
ldr.atten(ADC.ATTN_11DB)  # Full range: 0-3.3V

while True:
    light_level = ldr.read()

    print(f"Light Level: {light_level}")

    time.sleep(1)
    send_to_server(f"L:{light_level}")