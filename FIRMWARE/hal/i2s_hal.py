"""Thin wrapper around machine.I2S."""

try:
    from machine import I2S, Pin
except ImportError:  # Host-side fallback.
    I2S = None
    Pin = None


class I2SHAL:
    MODE_TX = "tx"
    MODE_RX = "rx"

    def __init__(self, i2s_id, mode="tx", bits=16, fmt="mono", rate=16000, ibuf=4096, sck=None, ws=None, sd=None):
        self.i2s_id = i2s_id
        self.mode = mode
        self.bits = bits
        self.fmt = fmt
        self.rate = rate
        self.ibuf = ibuf
        self.sck = sck
        self.ws = ws
        self.sd = sd
        self._i2s = None

    def init(self):
        if I2S is None or Pin is None:
            raise RuntimeError("machine.I2S is unavailable in this runtime")

        mode = I2S.TX if self.mode == self.MODE_TX else I2S.RX
        fmt = I2S.MONO if self.fmt == "mono" else I2S.STEREO
        bits = I2S.B16 if self.bits == 16 else I2S.B32

        self._i2s = I2S(
            self.i2s_id,
            sck=Pin(self.sck),
            ws=Pin(self.ws),
            sd=Pin(self.sd),
            mode=mode,
            bits=bits,
            format=fmt,
            rate=self.rate,
            ibuf=self.ibuf,
        )
        return self._i2s

    def available(self):
        return self._i2s is not None

    def write(self, data):
        if not self._i2s:
            return 0
        return self._i2s.write(data)

    def readinto(self, buf):
        if not self._i2s:
            return 0
        return self._i2s.readinto(buf)

    def deinit(self):
        if self._i2s:
            self._i2s.deinit()
        self._i2s = None
