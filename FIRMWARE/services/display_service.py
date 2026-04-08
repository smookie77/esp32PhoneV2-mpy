"""Display system service responsible for composition and refresh cadence."""

try:
    from time import ticks_diff, ticks_ms
except ImportError:
    import time

    def ticks_ms():
        return int(time.monotonic() * 1000)

    def ticks_diff(a, b):
        return a - b


class DisplayService:
    name = "display"

    def __init__(self, driver, event_bus=None, refresh_interval_ms=33):
        self.driver = driver
        self.event_bus = event_bus
        self.refresh_interval_ms = refresh_interval_ms
        self._dirty = True
        self._last_refresh_ms = 0

    def init(self):
        self.driver.init()
        self.clear()
        self.refresh()

    def update(self):
        now = ticks_ms()
        if self._dirty and ticks_diff(now, self._last_refresh_ms) >= self.refresh_interval_ms:
            self.refresh()

    def clear(self):
        self.driver.clear()
        self._dirty = True

    def draw_text(self, text, x=0, y=0):
        self.driver.text(str(text), int(x), int(y))
        self._dirty = True

    def draw_status_bar(self, signal=None, wifi=None, title="ESP32PHONE"):
        status = "{} S:{} W:{}".format(title, signal if signal is not None else "-", wifi if wifi is not None else "-")
        self.driver.text(status[:21], 0, 0)
        self._dirty = True

    def draw_menu(self, title, items, selected_index):
        self.clear()
        self.draw_text(title, 0, 0)
        base_y = 12
        for idx, item in enumerate(items[:5]):
            marker = ">" if idx == selected_index else " "
            self.draw_text("{}{}".format(marker, item), 0, base_y + idx * 10)

    def set_contrast(self, value):
        self.driver.set_contrast(value)
        self._dirty = True

    def refresh(self):
        self.driver.update()
        self._dirty = False
        self._last_refresh_ms = ticks_ms()
