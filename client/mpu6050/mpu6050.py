from machine import I2C


class accel():
    def __init__(self, i2c, addr=0x68):
        self.i2c = i2c
        self.addr = addr
        self.i2c.writeto(self.addr, bytearray([0x6B, 0]))  # Wake up

    def get_raw_values(self):
        data = self.i2c.readfrom_mem(self.addr, 0x3B, 14)
        return data

    def get_values(self):
        raw = self.get_raw_values()
        vals = {}
        vals["AcX"] = self._combine(raw[0], raw[1])
        vals["AcY"] = self._combine(raw[2], raw[3])
        vals["AcZ"] = self._combine(raw[4], raw[5])
        vals["Tmp"] = (self._combine(raw[6], raw[7]) / 340.0) + 36.53
        vals["GyX"] = self._combine(raw[8], raw[9])
        vals["GyY"] = self._combine(raw[10], raw[11])
        vals["GyZ"] = self._combine(raw[12], raw[13])
        return vals

    def _combine(self, high, low):
        value = (high << 8) | low
        if value >= 0x8000:
            value = -((65535 - value) + 1)
        return value

    def get_accel_g(self):
        vals = self.get_values()
        # Default sensitivity: 16384 LSB/g
        return {
            "x": vals["AcX"] / 16384.0,
            "y": vals["AcY"] / 16384.0,
            "z": vals["AcZ"] / 16384.0
        }

    def get_gyro_dps(self):
        vals = self.get_values()
        # Default sensitivity: 131 LSB/(°/s)
        return {
            "x": vals["GyX"] / 131.0,
            "y": vals["GyY"] / 131.0,
            "z": vals["GyZ"] / 131.0
        }