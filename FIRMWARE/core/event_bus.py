"""Simple event bus with a bounded in-memory queue."""


class EventBus:
    def __init__(self, max_queue=64):
        self._handlers = {}
        self._queue = []
        self._max_queue = max_queue
        self._error_handler = None

    def set_error_handler(self, handler):
        self._error_handler = handler

    def subscribe(self, event, handler):
        handlers = self._handlers.get(event)
        if handlers is None:
            handlers = []
            self._handlers[event] = handlers
        if handler not in handlers:
            handlers.append(handler)

    def unsubscribe(self, event, handler):
        handlers = self._handlers.get(event, [])
        if handler in handlers:
            handlers.remove(handler)

    def emit(self, event, data=None):
        if len(self._queue) >= self._max_queue:
            self._queue.pop(0)
        self._queue.append((event, data))

    def process(self, max_events=32):
        processed = 0
        while self._queue and processed < max_events:
            event, data = self._queue.pop(0)
            for handler in self._handlers.get(event, []):
                try:
                    handler(data)
                except Exception as exc:  # Keep runtime alive on handler failure.
                    if self._error_handler:
                        self._error_handler(event, handler, exc)
            processed += 1
        return processed
