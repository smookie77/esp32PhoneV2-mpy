"""MAX98357A output wrapper using I2S HAL."""


class MAX98357A:
    def __init__(self, i2s=None):
        self.i2s = i2s
        self._running = False
        self._volume = 80

    def init(self, i2s=None):
        if i2s is not None:
            self.i2s = i2s
        if self.i2s is None:
            raise RuntimeError("MAX98357A requires an initialized I2S HAL")
        if hasattr(self.i2s, "available") and not self.i2s.available():
            self.i2s.init()

    def start(self):
        self._running = True

    def stop(self):
        self._running = False

    def write(self, samples):
        if not self._running:
            return 0
        if isinstance(samples, str):
            samples = samples.encode()
        return self.i2s.write(samples)

    def set_volume(self, level):
        self._volume = max(0, min(100, int(level)))
        return self._volume

    @property
    def volume(self):
        return self._volume
