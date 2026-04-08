"""Framebuffer-based ST7567 display driver with I2C/SPI backends."""

try:
    import framebuf
except ImportError:
    framebuf = None


class ST7567:
    def __init__(
        self,
        spi=None,
        i2c=None,
        mode="i2c",
        address=0x3F,
        width=128,
        height=64,
        dc_pin=None,
        cs_pin=None,
        rst_pin=None,
    ):
        self.spi = spi
        self.i2c = i2c
        self.mode = mode
        self.address = address
        self.width = width
        self.height = height
        self.pages = self.height // 8

        self.dc_pin = dc_pin
        self.cs_pin = cs_pin
        self.rst_pin = rst_pin

        self.buffer = bytearray(self.width * self.pages)
        self.fb = None
        if framebuf is not None:
            self.fb = framebuf.FrameBuffer(self.buffer, self.width, self.height, framebuf.MONO_VLSB)

        self._contrast = 0x20
        self._inverted = False
        self._initialized = False

    def init(self, spi=None, pins=None, i2c=None):
        if spi is not None:
            self.spi = spi
        if i2c is not None:
            self.i2c = i2c
        if pins:
            self.dc_pin = pins.get("dc", self.dc_pin)
            self.cs_pin = pins.get("cs", self.cs_pin)
            self.rst_pin = pins.get("rst", self.rst_pin)

        self.reset()
        self.init_display()
        return True

    def reset(self):
        if self.rst_pin is not None:
            self.rst_pin.value(0)
            self.rst_pin.value(1)

    def init_display(self):
        init_sequence = (
            0xAE,  # display off
            0xA2,  # bias 1/9
            0xA0,  # ADC select normal
            0xC8,  # common output reverse
            0x22,  # resistor ratio
            0x2F,  # power control
            0x40,  # display start line
            0xA6,  # normal display
            0xAF,  # display on
        )
        for cmd in init_sequence:
            self._send_command(cmd)
        self.set_contrast(self._contrast)
        self.clear()
        self.update()
        self._initialized = True

    def clear(self):
        if self.fb is not None:
            self.fb.fill(0)
        else:
            for i in range(len(self.buffer)):
                self.buffer[i] = 0

    def update(self):
        for page in range(self.pages):
            self._send_command(0xB0 | page)
            self._send_command(0x10)
            self._send_command(0x00)
            start = page * self.width
            end = start + self.width
            self._send_data(self.buffer[start:end])

    def pixel(self, x, y, color):
        if self.fb is None:
            return
        self.fb.pixel(x, y, color)

    def text(self, string, x, y):
        if self.fb is None:
            return
        self.fb.text(string, x, y, 1)

    def draw_bitmap(self, buffer):
        limit = min(len(self.buffer), len(buffer))
        self.buffer[:limit] = buffer[:limit]

    def set_contrast(self, value):
        value = max(0, min(63, int(value)))
        self._contrast = value
        self._send_command(0x81)
        self._send_command(value)

    def invert(self, flag):
        self._inverted = bool(flag)
        self._send_command(0xA7 if self._inverted else 0xA6)

    def _send_command(self, cmd):
        if self.mode == "i2c":
            self.i2c.writeto(self.address, bytes((0x00, cmd & 0xFF)))
            return

        self._select_chip()
        if self.dc_pin is not None:
            self.dc_pin.value(0)
        self.spi.write(bytes((cmd & 0xFF,)))
        self._deselect_chip()

    def _send_data(self, data):
        if self.mode == "i2c":
            chunk_size = 16
            for idx in range(0, len(data), chunk_size):
                chunk = data[idx : idx + chunk_size]
                self.i2c.writeto(self.address, bytes((0x40,)) + chunk)
            return

        self._select_chip()
        if self.dc_pin is not None:
            self.dc_pin.value(1)
        self.spi.write(data)
        self._deselect_chip()

    def _select_chip(self):
        if self.cs_pin is not None:
            self.cs_pin.value(0)

    def _deselect_chip(self):
        if self.cs_pin is not None:
            self.cs_pin.value(1)
