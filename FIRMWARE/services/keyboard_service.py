"""Keyboard service with matrix scan and state change detection."""

try:
    from time import ticks_diff, ticks_ms
except ImportError:
    import time

    def ticks_ms():
        return int(time.monotonic() * 1000)

    def ticks_diff(a, b):
        return a - b


class KeyboardService:
    name = "keyboard"

    KEYMAP = (
        ("X", "U", "Y"),
        ("L", "O", "R"),
        ("C", "D", "E"),
        ("1", "2", "3"),
        ("4", "5", "6"),
        ("7", "8", "9"),
        ("*", "0", "#"),
    )

    def __init__(self, driver, event_bus=None, rows=None, cols=None, scan_interval_ms=25, hold_ms=600):
        self.driver = driver
        self.event_bus = event_bus
        self.rows = rows or [0, 1, 2, 3, 4, 5, 6]
        self.cols = cols or [8, 9, 10]
        self.scan_interval_ms = scan_interval_ms
        self.hold_ms = hold_ms

        self._pressed = {}
        self._event_queue = []
        self._callbacks = {
            "press": [],
            "release": [],
            "hold": [],
        }
        self._last_scan_ms = 0

    def init(self):
        self.driver.init()

        for row_pin in self.rows:
            self.driver.configure_pin(row_pin, self.driver.MODE_INPUT)

        for col_pin in self.cols:
            self.driver.configure_pin(col_pin, self.driver.MODE_OUTPUT)
            self.driver.set_pin(col_pin, 1)

        self._last_scan_ms = ticks_ms()

    def update(self):
        now = ticks_ms()
        if ticks_diff(now, self._last_scan_ms) < self.scan_interval_ms:
            return
        self._last_scan_ms = now

        active = self._scan_matrix()
        prev = set(self._pressed.keys())

        for key in active - prev:
            self._pressed[key] = {"since": now, "hold_sent": False}
            self._dispatch("press", key)

        for key in prev - active:
            self._pressed.pop(key, None)
            self._dispatch("release", key)

        for key in active:
            info = self._pressed.get(key)
            if not info:
                continue
            if not info["hold_sent"] and ticks_diff(now, info["since"]) >= self.hold_ms:
                info["hold_sent"] = True
                self._dispatch("hold", key)

    def get_key_event(self):
        if not self._event_queue:
            return None
        return self._event_queue.pop(0)

    def on_press(self, callback):
        self._register_callback("press", callback)

    def on_release(self, callback):
        self._register_callback("release", callback)

    def on_hold(self, callback):
        self._register_callback("hold", callback)

    def _scan_matrix(self):
        pressed = set()
        for col_index, col_pin in enumerate(self.cols):
            for out_pin in self.cols:
                self.driver.set_pin(out_pin, 1)
            self.driver.set_pin(col_pin, 0)

            for row_index, row_pin in enumerate(self.rows):
                level = self.driver.read_pin(row_pin)
                if level == 0:  # Pull-up matrix: LOW means pressed.
                    pressed.add(self.KEYMAP[row_index][col_index])

            self.driver.set_pin(col_pin, 1)

        return pressed

    def _dispatch(self, event_type, key):
        payload = {"type": event_type, "key": key}
        self._event_queue.append(payload)

        bus_event = "key_{}".format(event_type)
        if self.event_bus:
            self.event_bus.emit(bus_event, payload)

        for callback in self._callbacks[event_type]:
            callback(payload)

    def _register_callback(self, event_type, callback):
        if callback not in self._callbacks[event_type]:
            self._callbacks[event_type].append(callback)
