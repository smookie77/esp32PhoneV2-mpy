"""Lifecycle manager for all runtime services."""


def _is_awaitable(value):
    return hasattr(value, "__await__")


class ServiceManager:
    STATE_STOPPED = "stopped"
    STATE_RUNNING = "running"
    STATE_ERROR = "error"

    def __init__(self, event_bus=None):
        self._event_bus = event_bus
        self._services = []
        self._by_name = {}
        self._status = {}

    def register(self, service):
        name = getattr(service, "name", None)
        if not name:
            raise ValueError("Service must expose a non-empty 'name' attribute")
        if name in self._by_name:
            raise ValueError("Service already registered: {}".format(name))
        self._services.append(service)
        self._by_name[name] = service
        self._status[name] = {
            "state": self.STATE_STOPPED,
            "error": None,
        }

    def get_service(self, name):
        return self._by_name.get(name)

    def status(self, name):
        return self._status.get(name, {"state": self.STATE_ERROR, "error": "unknown service"})

    async def init_all(self):
        for service in self._services:
            await self._call(service, "init")

    async def update_all(self):
        for service in self._services:
            await self._call(service, "update")

    async def stop_all(self):
        for service in self._services:
            await self._call(service, "stop")

    async def _call(self, service, method_name):
        method = getattr(service, method_name, None)
        if method is None:
            return

        name = service.name
        try:
            result = method()
            if _is_awaitable(result):
                await result
            if method_name in ("init", "update"):
                self._status[name]["state"] = self.STATE_RUNNING
                self._status[name]["error"] = None
            elif method_name == "stop":
                self._status[name]["state"] = self.STATE_STOPPED
                self._status[name]["error"] = None
        except Exception as exc:
            self._status[name]["state"] = self.STATE_ERROR
            self._status[name]["error"] = str(exc)
            if self._event_bus:
                self._event_bus.emit("service_error", {
                    "service": name,
                    "method": method_name,
                    "error": str(exc),
                })
