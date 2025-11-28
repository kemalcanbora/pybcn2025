from machine import I2C, Pin
from ble import send_to_server
import mpu6050
import time

# Initialize I2C
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)

# Initialize MPU-6050
mpu = mpu6050.accel(i2c)

while True:
    # Get raw values
    vals = mpu.get_values()

    # Get scaled values
    accel = mpu.get_accel_g()  # in g (gravity)
    gyro = mpu.get_gyro_dps()  # in degrees/second

    print(f"Accel: X={accel['x']:.2f}g  Y={accel['y']:.2f}g  Z={accel['z']:.2f}g")
    print(f"Gyro:  X={gyro['x']:.1f}°/s  Y={gyro['y']:.1f}°/s  Z={gyro['z']:.1f}°/s")
    print("-" * 40)
    send_to_server(f"A:{accel['x']:.2f},{accel['y']:.2f},{accel['z']:.2f};G:{gyro['x']:.1f},{gyro['y']:.1f},{gyro['z']:.1f}")

    time.sleep(0.5)
