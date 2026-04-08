"""PCM1809 input wrapper using I2S HAL."""


class PCM1809:
    def __init__(self, i2s=None):
        self.i2s = i2s
        self._running = False

    def init(self, i2s=None):
        if i2s is not None:
            self.i2s = i2s
        if self.i2s is None:
            raise RuntimeError("PCM1809 requires an initialized I2S HAL")
        if hasattr(self.i2s, "available") and not self.i2s.available():
            self.i2s.init()

    def start(self):
        self._running = True

    def stop(self):
        self._running = False

    def read(self, samples=512):
        if not self._running:
            return None
        buf = bytearray(samples)
        read = self.i2s.readinto(buf)
        if read is None or read <= 0:
            return None
        return bytes(buf[:read])
