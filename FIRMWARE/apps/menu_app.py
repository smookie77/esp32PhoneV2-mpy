"""Primary app router and menu controller."""


class MenuApp:
    def __init__(self, display_service, event_bus, app_entries):
        self.display = display_service
        self.event_bus = event_bus
        self.app_entries = list(app_entries)
        self.selected = 0
        self.active_app = None
        self._dirty = True

        if self.event_bus:
            self.event_bus.subscribe("key_press", self._on_key_press)

    def show_main_menu(self):
        self.active_app = None
        self._dirty = True
        self.render()

    def navigate(self, direction):
        if not self.app_entries:
            return
        self.selected = (self.selected + direction) % len(self.app_entries)
        self._dirty = True

    def select(self):
        if not self.app_entries:
            return
        _, app = self.app_entries[self.selected]
        self.active_app = app
        if hasattr(self.active_app, "open"):
            self.active_app.open()
        self._dirty = True

    def update(self):
        if self.active_app and hasattr(self.active_app, "update"):
            self.active_app.update()
        if self._dirty:
            self.render()

    def render(self):
        if self.active_app and hasattr(self.active_app, "render"):
            self.active_app.render()
            self._dirty = False
            return

        items = [name for name, _ in self.app_entries]
        self.display.draw_menu("MAIN MENU", items, self.selected)
        self.display.refresh()
        self._dirty = False

    def _on_key_press(self, event):
        if not event:
            return

        key = event.get("key")

        if self.active_app:
            if key == "E":
                if hasattr(self.active_app, "close"):
                    self.active_app.close()
                self.active_app = None
                self._dirty = True
                return

            if hasattr(self.active_app, "handle_key"):
                self.active_app.handle_key(key)
            self._dirty = True
            return

        if key in ("U", "L"):
            self.navigate(-1)
        elif key in ("D", "R"):
            self.navigate(1)
        elif key == "O":
            self.select()
