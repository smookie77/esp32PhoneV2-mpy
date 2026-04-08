"""Thin wrapper around machine.Pin."""

try:
    from machine import Pin
except ImportError:  # Host-side fallback.
    Pin = None


class GPIOPin:
    IN = "in"
    OUT = "out"

    def __init__(self, pin_no, mode="out", pull=None, initial=None):
        self.pin_no = pin_no
        self.mode = mode
        self.pull = pull
        self.initial = initial
        self._pin = None

    def init(self):
        if Pin is None:
            raise RuntimeError("machine.Pin is unavailable in this runtime")

        if self.mode == self.IN:
            pin_mode = Pin.IN
        else:
            pin_mode = Pin.OUT

        kwargs = {}
        if self.pull is not None:
            kwargs["pull"] = self.pull

        self._pin = Pin(self.pin_no, pin_mode, **kwargs)
        if self.initial is not None:
            self._pin.value(self.initial)
        return self._pin

    def value(self, val=None):
        if self._pin is None:
            raise RuntimeError("Pin is not initialized")
        if val is None:
            return self._pin.value()
        self._pin.value(val)

    def on(self):
        self.value(1)

    def off(self):
        self.value(0)
