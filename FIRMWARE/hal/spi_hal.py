"""Thin wrapper around machine.SPI."""

try:
    from machine import Pin, SPI
except ImportError:  # Host-side fallback.
    SPI = None
    Pin = None


class SPIHAL:
    def __init__(self, spi_id=1, baudrate=4000000, polarity=0, phase=0, sck=None, mosi=None, miso=None):
        self.spi_id = spi_id
        self.baudrate = baudrate
        self.polarity = polarity
        self.phase = phase
        self.sck = sck
        self.mosi = mosi
        self.miso = miso
        self._spi = None

    def init(self):
        if SPI is None:
            raise RuntimeError("machine.SPI is unavailable in this runtime")
        kwargs = {
            "baudrate": self.baudrate,
            "polarity": self.polarity,
            "phase": self.phase,
        }
        if Pin is not None and self.sck is not None:
            kwargs["sck"] = Pin(self.sck)
        if Pin is not None and self.mosi is not None:
            kwargs["mosi"] = Pin(self.mosi)
        if Pin is not None and self.miso is not None:
            kwargs["miso"] = Pin(self.miso)
        self._spi = SPI(self.spi_id, **kwargs)
        return self._spi

    def available(self):
        return self._spi is not None

    def write(self, data):
        if not self._spi:
            return 0
        if isinstance(data, str):
            data = data.encode()
        return self._spi.write(data)

    def read(self, nbytes, write=0x00):
        if not self._spi:
            return None
        return self._spi.read(nbytes, write)

    def write_readinto(self, out_buf, in_buf):
        if not self._spi:
            return
        self._spi.write_readinto(out_buf, in_buf)

    def deinit(self):
        if self._spi and hasattr(self._spi, "deinit"):
            self._spi.deinit()
        self._spi = None
