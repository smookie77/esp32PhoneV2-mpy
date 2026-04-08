"""Thin wrapper around machine.I2C."""

try:
    from machine import I2C, Pin, SoftI2C
except ImportError:  # Host-side fallback.
    I2C = None
    SoftI2C = None
    Pin = None


class I2CHAL:
    def __init__(self, bus_id=0, sda=None, scl=None, freq=400000, soft=False):
        self.bus_id = bus_id
        self.sda = sda
        self.scl = scl
        self.freq = freq
        self.soft = soft
        self._i2c = None

    def init(self):
        if Pin is None:
            raise RuntimeError("machine.I2C is unavailable in this runtime")
        sda_pin = Pin(self.sda) if self.sda is not None else None
        scl_pin = Pin(self.scl) if self.scl is not None else None

        if self.soft:
            if SoftI2C is None:
                raise RuntimeError("machine.SoftI2C is unavailable in this runtime")
            self._i2c = SoftI2C(sda=sda_pin, scl=scl_pin, freq=self.freq)
        else:
            if I2C is None:
                raise RuntimeError("machine.I2C is unavailable in this runtime")
            kwargs = {"freq": self.freq}
            if sda_pin is not None:
                kwargs["sda"] = sda_pin
            if scl_pin is not None:
                kwargs["scl"] = scl_pin
            self._i2c = I2C(self.bus_id, **kwargs)
        return self._i2c

    def available(self):
        return self._i2c is not None

    def scan(self):
        if not self._i2c:
            return []
        return self._i2c.scan()

    def readfrom_mem(self, addr, reg, nbytes):
        return self._i2c.readfrom_mem(addr, reg, nbytes)

    def writeto_mem(self, addr, reg, data):
        return self._i2c.writeto_mem(addr, reg, data)

    def writeto(self, addr, data):
        return self._i2c.writeto(addr, data)

    def readfrom(self, addr, nbytes):
        return self._i2c.readfrom(addr, nbytes)
