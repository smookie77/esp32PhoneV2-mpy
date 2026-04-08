"""uasyncio-backed cooperative scheduler."""

try:
    import uasyncio as asyncio
except ImportError:
    import asyncio


def _is_awaitable(value):
    return hasattr(value, "__await__")


async def _sleep_ms(delay_ms):
    if hasattr(asyncio, "sleep_ms"):
        await asyncio.sleep_ms(delay_ms)
    else:
        await asyncio.sleep(delay_ms / 1000)


class Scheduler:
    def __init__(self, idle_sleep_ms=50):
        self.idle_sleep_ms = idle_sleep_ms
        self._task_defs = []
        self._handles = []
        self._running = False

    def add_task(self, func, interval_ms, name=None, run_immediately=True):
        self._task_defs.append({
            "name": name or getattr(func, "__name__", "task"),
            "func": func,
            "interval_ms": max(1, int(interval_ms)),
            "run_immediately": run_immediately,
        })

    async def run(self):
        await _sleep_ms(self.idle_sleep_ms)

    async def run_forever(self):
        if self._running:
            return

        self._running = True
        self._handles = [
            asyncio.create_task(self._run_periodic(task_def))
            for task_def in self._task_defs
        ]

        try:
            while self._running:
                await _sleep_ms(self.idle_sleep_ms)
        finally:
            for handle in self._handles:
                handle.cancel()
            self._handles = []
            self._running = False

    def stop(self):
        self._running = False

    async def _run_periodic(self, task_def):
        if task_def["run_immediately"]:
            await self._invoke(task_def["func"])

        while self._running:
            await _sleep_ms(task_def["interval_ms"])
            await self._invoke(task_def["func"])

    async def _invoke(self, func):
        result = func()
        if _is_awaitable(result):
            await result
