"""GSM service wrapping SIM7680 driver behavior."""

try:
    from time import ticks_diff, ticks_ms
except ImportError:
    import time

    def ticks_ms():
        return int(time.monotonic() * 1000)

    def ticks_diff(a, b):
        return a - b


class GSMService:
    name = "gsm"

    def __init__(self, driver, event_bus=None, probe_interval_ms=5000):
        self.driver = driver
        self.event_bus = event_bus
        self.probe_interval_ms = probe_interval_ms

        self._ready = False
        self._signal = -1
        self._network = ""
        self._incoming_call_handlers = []
        self._sms_handlers = []
        self._last_probe_ms = 0

    def init(self):
        self.driver.init()
        self.driver.send_at("AT", timeout=2000)
        self.driver.send_at("ATE0", timeout=2000)
        self.driver.send_at("AT+CMGF=1", timeout=3000)
        self.driver.send_at("AT+CPIN?", timeout=3000)

    def update(self):
        self.driver.update()
        self._process_completed()
        self.process_urc()

        now = ticks_ms()
        if self._ready and ticks_diff(now, self._last_probe_ms) >= self.probe_interval_ms:
            self._last_probe_ms = now
            self.driver.get_signal()
            self.driver.get_network()

    def is_ready(self):
        return self._ready

    def has_signal(self):
        return self._signal > 0

    def call(self, number):
        return self.driver.dial(number)

    def hangup(self):
        return self.driver.hangup()

    def send_sms(self, number, text):
        return self.driver.send_sms(number, text)

    def list_sms(self):
        return self.driver.list_sms()

    def read_sms(self, index):
        return self.driver.read_sms(index)

    def delete_sms(self, index):
        return self.driver.delete_sms(index)

    def on_incoming_call(self, callback):
        if callback not in self._incoming_call_handlers:
            self._incoming_call_handlers.append(callback)

    def on_sms(self, callback):
        if callback not in self._sms_handlers:
            self._sms_handlers.append(callback)

    def process_urc(self):
        for line in self.driver.check_urc():
            if line.startswith("RING") or line.startswith("+CLIP:"):
                for callback in self._incoming_call_handlers:
                    callback(line)
                if self.event_bus:
                    self.event_bus.emit("gsm_incoming_call", {"line": line})
            elif line.startswith("+CMTI:"):
                for callback in self._sms_handlers:
                    callback(line)
                if self.event_bus:
                    self.event_bus.emit("gsm_sms", {"line": line})
            elif line.startswith("NO CARRIER"):
                if self.event_bus:
                    self.event_bus.emit("gsm_call_ended", {"line": line})

    def _process_completed(self):
        for result in self.driver.pop_completed():
            request = result.get("request", {})
            cmd = request.get("cmd", "")
            status = result.get("status")
            response = result.get("response", [])

            if cmd in ("AT", "ATE0") and status == "ok":
                self._ready = True
            if cmd == "AT+CPIN?" and status == "ok":
                self._ready = self._ready and any("READY" in line for line in response)
            if cmd == "AT+CSQ" and status == "ok":
                self._signal = self._parse_signal(response)
            if cmd == "AT+COPS?" and status == "ok":
                self._network = self._parse_network(response)

            if self.event_bus:
                self.event_bus.emit(
                    "gsm_command_done",
                    {
                        "cmd": cmd,
                        "status": status,
                        "response": response,
                    },
                )

    @staticmethod
    def _parse_signal(lines):
        for line in lines:
            if line.startswith("+CSQ:"):
                payload = line.split(":", 1)[1].strip()
                first = payload.split(",", 1)[0].strip()
                try:
                    return int(first)
                except ValueError:
                    return -1
        return -1

    @staticmethod
    def _parse_network(lines):
        for line in lines:
            if line.startswith("+COPS:"):
                return line
        return ""
