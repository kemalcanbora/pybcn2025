from machine import Pin
import dht
import time
from ble import send_to_server

sensor = dht.DHT22(Pin(4))

while True:
    try:
        sensor.measure()

        temp = sensor.temperature()
        humidity = sensor.humidity()

        print(f"Temperature: {temp}°C")
        print(f"Humidity: {humidity}%")
        print("-" * 30)
        send_to_server(f"T:{temp:.1f};H:{humidity:.1f}")

    except OSError as e:
        print("Failed to read sensor:", e)

    time.sleep(2)

