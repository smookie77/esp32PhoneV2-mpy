"""Thin wrapper around machine.UART."""

try:
    from machine import Pin, UART
except ImportError:  # Host-side fallback.
    Pin = None
    UART = None


class UARTHAL:
    def __init__(self, uart_id, baudrate=115200, tx=None, rx=None, timeout=0, rxbuf=1024):
        self.uart_id = uart_id
        self.baudrate = baudrate
        self.tx = tx
        self.rx = rx
        self.timeout = timeout
        self.rxbuf = rxbuf
        self._uart = None

    def init(self):
        if UART is None:
            raise RuntimeError("machine.UART is unavailable in this runtime")
        kwargs = {
            "baudrate": self.baudrate,
            "timeout": self.timeout,
            "rxbuf": self.rxbuf,
        }
        if self.tx is not None:
            kwargs["tx"] = Pin(self.tx)
        if self.rx is not None:
            kwargs["rx"] = Pin(self.rx)
        self._uart = UART(self.uart_id, **kwargs)
        return self._uart

    def available(self):
        return self._uart is not None

    def write(self, data):
        if not self._uart:
            return 0
        if isinstance(data, str):
            data = data.encode()
        return self._uart.write(data)

    def read(self, nbytes=None):
        if not self._uart:
            return None
        return self._uart.read(nbytes)

    def readline(self):
        if not self._uart:
            return None
        return self._uart.readline()

    def any(self):
        if not self._uart:
            return 0
        return self._uart.any()

    def read_nonblocking(self, max_bytes=128):
        if not self._uart:
            return None
        available = self._uart.any()
        if available <= 0:
            return None
        return self._uart.read(min(available, max_bytes))

    def deinit(self):
        if self._uart and hasattr(self._uart, "deinit"):
            self._uart.deinit()
        self._uart = None
