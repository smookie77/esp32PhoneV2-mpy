"""Driver for the TCA9555 I2C GPIO expander."""


class TCA9555:
    MODE_INPUT = 1
    MODE_OUTPUT = 0

    REG_INPUT0 = 0x00
    REG_INPUT1 = 0x01
    REG_OUTPUT0 = 0x02
    REG_OUTPUT1 = 0x03
    REG_POLARITY0 = 0x04
    REG_POLARITY1 = 0x05
    REG_CONFIG0 = 0x06
    REG_CONFIG1 = 0x07

    def __init__(self, i2c=None, address=0x20):
        self.i2c = i2c
        self.address = address
        self._config = 0xFFFF  # 1=input, 0=output
        self._output = 0xFFFF  # outputs default high
        self._last_input = 0xFFFF
        self._initialized = False

    def init(self, i2c=None, address=None):
        if i2c is not None:
            self.i2c = i2c
        if address is not None:
            self.address = address
        if self.i2c is None:
            raise RuntimeError("TCA9555 requires an initialized I2C HAL")

        self._write_reg16(self.REG_CONFIG0, self._config)
        self._write_reg16(self.REG_OUTPUT0, self._output)
        self._last_input = self.read_port()
        self._initialized = True
        return True

    def read_port(self):
        return self._read_reg16(self.REG_INPUT0)

    def write_port(self, value):
        self._output = value & 0xFFFF
        self._write_reg16(self.REG_OUTPUT0, self._output)

    def read_pins(self):
        raw = self.read_port()
        return [(raw >> bit) & 0x01 for bit in range(16)]

    def read_pin(self, pin):
        if pin < 0 or pin > 15:
            raise ValueError("pin must be in range 0..15")
        raw = self.read_port()
        return (raw >> pin) & 0x01

    def set_pin(self, pin, value):
        if pin < 0 or pin > 15:
            raise ValueError("pin must be in range 0..15")
        mask = 1 << pin
        if value:
            self._output |= mask
        else:
            self._output &= ~mask
        self._write_reg16(self.REG_OUTPUT0, self._output)

    def get_input_state(self):
        return self.read_port()

    def get_changed_pins(self):
        current = self.read_port()
        changed_mask = current ^ self._last_input
        self._last_input = current
        changed = [bit for bit in range(16) if (changed_mask >> bit) & 0x01]
        return changed

    def configure_pin(self, pin, mode):
        if pin < 0 or pin > 15:
            raise ValueError("pin must be in range 0..15")
        if mode not in (self.MODE_INPUT, self.MODE_OUTPUT):
            raise ValueError("mode must be MODE_INPUT or MODE_OUTPUT")

        mask = 1 << pin
        if mode == self.MODE_INPUT:
            self._config |= mask
        else:
            self._config &= ~mask
        self._write_reg16(self.REG_CONFIG0, self._config)

    def _read_reg16(self, reg):
        data = self.i2c.readfrom_mem(self.address, reg, 2)
        return data[0] | (data[1] << 8)

    def _write_reg16(self, reg, value):
        payload = bytes((value & 0xFF, (value >> 8) & 0xFF))
        self.i2c.writeto_mem(self.address, reg, payload)
