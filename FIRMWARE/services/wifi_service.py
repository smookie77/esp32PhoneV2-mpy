"""Non-blocking Wi-Fi service."""

try:
    from time import ticks_diff, ticks_ms
except ImportError:
    import time

    def ticks_ms():
        return int(time.monotonic() * 1000)

    def ticks_diff(a, b):
        return a - b

try:
    import network
except ImportError:
    network = None


class WiFiService:
    name = "wifi"

    STATE_IDLE = "idle"
    STATE_CONNECTING = "connecting"
    STATE_CONNECTED = "connected"
    STATE_FAILED = "failed"
    STATE_UNAVAILABLE = "unavailable"

    def __init__(self, event_bus=None, ssid="", password="", hostname="esp32phone", connect_timeout_ms=12000, retry_interval_ms=15000):
        self.event_bus = event_bus
        self.ssid = ssid
        self.password = password
        self.hostname = hostname
        self.connect_timeout_ms = connect_timeout_ms
        self.retry_interval_ms = retry_interval_ms

        self._wlan = None
        self.state = self.STATE_IDLE
        self._connect_started_ms = 0
        self._retry_after_ms = 0

    def init(self):
        if network is None:
            self.state = self.STATE_UNAVAILABLE
            return

        self._wlan = network.WLAN(network.STA_IF)
        self._wlan.active(True)
        if hasattr(self._wlan, "config"):
            try:
                self._wlan.config(hostname=self.hostname)
            except Exception:
                pass

        if self.ssid:
            self.connect(self.ssid, self.password)

    def update(self):
        if self.state == self.STATE_UNAVAILABLE or self._wlan is None:
            return

        now = ticks_ms()

        if self.state == self.STATE_CONNECTING:
            if self._wlan.isconnected():
                self.state = self.STATE_CONNECTED
                if self.event_bus:
                    self.event_bus.emit("wifi_connected", {"ip": self.get_ip()})
                return

            if ticks_diff(now, self._connect_started_ms) > self.connect_timeout_ms:
                self.state = self.STATE_FAILED
                self._retry_after_ms = now + self.retry_interval_ms
                if self.event_bus:
                    self.event_bus.emit("wifi_failed", {"reason": "timeout"})
                return

        if self.state == self.STATE_CONNECTED and not self._wlan.isconnected():
            self.state = self.STATE_FAILED
            self._retry_after_ms = now + self.retry_interval_ms
            if self.event_bus:
                self.event_bus.emit("wifi_disconnected", None)
            return

        if self.state == self.STATE_FAILED and ticks_diff(now, self._retry_after_ms) >= 0:
            if self.ssid:
                self.connect(self.ssid, self.password)

    def connect(self, ssid, password):
        self.ssid = ssid
        self.password = password
        if self._wlan is None:
            return False
        self._wlan.connect(self.ssid, self.password)
        self.state = self.STATE_CONNECTING
        self._connect_started_ms = ticks_ms()
        return True

    def is_connected(self):
        return self._wlan is not None and self._wlan.isconnected()

    def get_ip(self):
        if not self.is_connected():
            return "0.0.0.0"
        return self._wlan.ifconfig()[0]
