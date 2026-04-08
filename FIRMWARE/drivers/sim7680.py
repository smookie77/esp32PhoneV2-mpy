"""Asynchronous SIM7680 modem driver with queued AT commands."""

try:
    from time import ticks_diff, ticks_ms
except ImportError:
    import time

    def ticks_ms():
        return int(time.monotonic() * 1000)

    def ticks_diff(a, b):
        return a - b


class SIM7680:
    def __init__(self, uart=None, event_bus=None, ri_pin=None, pwrkey_pin=None, rst_pin=None):
        self.uart = uart
        self.event_bus = event_bus
        self.ri_pin = ri_pin
        self.pwrkey_pin = pwrkey_pin
        self.rst_pin = rst_pin

        self._queue = []
        self._pending = None
        self._completed = []
        self._latest_response = []
        self._urc = []
        self._next_id = 1

    def init(self, uart=None):
        if uart is not None:
            self.uart = uart
        if self.uart is None:
            raise RuntimeError("SIM7680 requires an initialized UART HAL")

    def send_at(self, cmd, timeout=2000, ok="OK", err="ERROR"):
        req_id = self._next_id
        self._next_id += 1
        self._queue.append(
            {
                "id": req_id,
                "type": "at",
                "cmd": cmd,
                "timeout": timeout,
                "ok": ok,
                "err": err,
                "response": [],
                "started": None,
            }
        )
        return req_id

    def send_raw(self, payload, timeout=4000, ok="OK", err="ERROR"):
        req_id = self._next_id
        self._next_id += 1
        if isinstance(payload, str):
            payload = payload.encode()
        self._queue.append(
            {
                "id": req_id,
                "type": "raw",
                "payload": payload,
                "timeout": timeout,
                "ok": ok,
                "err": err,
                "response": [],
                "started": None,
            }
        )
        return req_id

    def read_response(self, request_id=None):
        if request_id is None:
            return list(self._latest_response)
        for entry in reversed(self._completed):
            if entry["id"] == request_id:
                return list(entry["response"])
        return []

    def pop_completed(self):
        completed = self._completed
        self._completed = []
        return completed

    def wait_for(self, ok="OK", err="ERROR"):
        # Non-blocking state probe for latest command response.
        for line in reversed(self._latest_response):
            if ok and (line == ok or line.endswith(ok)):
                return ok
            if err and (line == err or line.startswith(err)):
                return err
        return None

    def get_imei(self):
        return self.send_at("AT+GSN", timeout=3000)

    def get_sim_status(self):
        return self.send_at("AT+CPIN?", timeout=3000)

    def get_signal(self):
        return self.send_at("AT+CSQ", timeout=3000)

    def get_network(self):
        return self.send_at("AT+COPS?", timeout=3000)

    def dial(self, number):
        return self.send_at("ATD{};".format(number), timeout=8000)

    def answer(self):
        return self.send_at("ATA", timeout=3000)

    def hangup(self):
        return self.send_at("ATH", timeout=3000)

    def call_status(self):
        return self.send_at("AT+CLCC", timeout=3000)

    def send_sms(self, number, text):
        self.send_at("AT+CMGF=1", timeout=3000)
        self.send_at('AT+CMGS="{}"'.format(number), timeout=5000, ok=">", err="ERROR")
        return self.send_raw(text + chr(26), timeout=12000, ok="OK", err="ERROR")

    def list_sms(self):
        return self.send_at('AT+CMGL="ALL"', timeout=8000)

    def read_sms(self, index):
        return self.send_at("AT+CMGR={}".format(index), timeout=5000)

    def delete_sms(self, index):
        return self.send_at("AT+CMGD={}".format(index), timeout=3000)

    def attach(self):
        return self.send_at("AT+CGATT=1", timeout=5000)

    def activate_pdp(self):
        return self.send_at("AT+CGACT=1,1", timeout=8000)

    def http_get(self, url):
        self.send_at("AT+HTTPINIT", timeout=4000)
        self.send_at('AT+HTTPPARA="CID",1', timeout=3000)
        self.send_at('AT+HTTPPARA="URL","{}"'.format(url), timeout=6000)
        self.send_at("AT+HTTPACTION=0", timeout=12000)
        return self.send_at("AT+HTTPREAD", timeout=12000)

    def check_urc(self):
        urc = self._urc
        self._urc = []
        return urc

    def update(self):
        self._start_next()
        self._poll_uart()
        self._check_timeout()

    def _start_next(self):
        if self._pending is not None or not self._queue:
            return
        self._pending = self._queue.pop(0)
        self._pending["started"] = ticks_ms()

        if self._pending["type"] == "at":
            self.uart.write(self._pending["cmd"] + "\r\n")
        else:
            self.uart.write(self._pending["payload"])

    def _poll_uart(self):
        while self.uart.any():
            raw = self.uart.readline()
            if not raw:
                raw = self.uart.read_nonblocking(128)
                if not raw:
                    break
            line = self._normalize_line(raw)
            if not line:
                continue
            self._handle_line(line)

    def _handle_line(self, line):
        if self._is_urc(line):
            self._urc.append(line)
            if self.event_bus:
                self.event_bus.emit("gsm_urc", {"line": line})

        if not self._pending:
            return

        if self._pending["type"] == "at" and line == self._pending.get("cmd"):
            return

        self._pending["response"].append(line)

        ok_token = self._pending.get("ok")
        err_token = self._pending.get("err")

        if ok_token == ">" and line.endswith(">"):
            self._complete_pending("ok")
            return

        if ok_token and (line == ok_token or line.endswith(ok_token)):
            self._complete_pending("ok")
            return

        if err_token and (line == err_token or line.startswith(err_token)):
            self._complete_pending("error")

    def _check_timeout(self):
        if not self._pending:
            return
        elapsed = ticks_diff(ticks_ms(), self._pending["started"])
        if elapsed >= self._pending["timeout"]:
            self._complete_pending("timeout")

    def _complete_pending(self, status):
        result = {
            "id": self._pending["id"],
            "status": status,
            "response": list(self._pending["response"]),
            "request": dict(self._pending),
        }
        self._latest_response = result["response"]
        self._completed.append(result)
        if self.event_bus:
            self.event_bus.emit("gsm_response", result)
        self._pending = None

    def _is_urc(self, line):
        urc_prefixes = (
            "RING",
            "NO CARRIER",
            "+CMTI:",
            "+CMT:",
            "+CLIP:",
            "+CREG:",
            "+CGREG:",
            "+CGEV:",
        )
        for prefix in urc_prefixes:
            if line.startswith(prefix):
                return True
        return False

    @staticmethod
    def _normalize_line(raw):
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", "ignore")
        return raw.strip()
