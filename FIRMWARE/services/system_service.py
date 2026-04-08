"""System health service for heartbeat and lightweight telemetry."""

import gc

try:
    from time import ticks_diff, ticks_ms
except ImportError:
    import time

    def ticks_ms():
        return int(time.monotonic() * 1000)

    def ticks_diff(a, b):
        return a - b


class SystemService:
    name = "system"

    def __init__(self, event_bus=None, heartbeat_ms=1000):
        self.event_bus = event_bus
        self.heartbeat_ms = heartbeat_ms
        self._started_ms = 0
        self._last_heartbeat_ms = 0

    def init(self):
        self._started_ms = ticks_ms()
        self._last_heartbeat_ms = self._started_ms

    def update(self):
        now = ticks_ms()
        if ticks_diff(now, self._last_heartbeat_ms) < self.heartbeat_ms:
            return

        self._last_heartbeat_ms = now
        payload = {
            "uptime_ms": ticks_diff(now, self._started_ms),
            "mem_free": gc.mem_free() if hasattr(gc, "mem_free") else None,
        }
        if self.event_bus:
            self.event_bus.emit("system_heartbeat", payload)
