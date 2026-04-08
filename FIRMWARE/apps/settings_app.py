"""Settings app with persistent config for volume and contrast."""


class SettingsApp:
    def __init__(self, display_service, audio_service, storage):
        self.display = display_service
        self.audio = audio_service
        self.storage = storage

        self.active = False
        self.selected = 0
        self.items = ["Volume", "Contrast"]

        persisted = self.storage.load({"volume": 80, "contrast": 32})
        self.volume = int(persisted.get("volume", 80))
        self.contrast = int(persisted.get("contrast", 32))

    def open(self):
        self.active = True
        self.render()

    def close(self):
        self.active = False
        self._persist()

    def update(self):
        return

    def handle_key(self, key):
        if not self.active:
            return

        if key == "U":
            self.selected = (self.selected - 1) % len(self.items)
        elif key == "D":
            self.selected = (self.selected + 1) % len(self.items)
        elif key == "L":
            self._adjust(-1)
        elif key == "R":
            self._adjust(1)
        elif key == "O":
            self._persist()

        self.render()

    def render(self):
        if not self.active:
            return
        self.display.clear()
        self.display.draw_text("SETTINGS", 0, 0)
        marker0 = ">" if self.selected == 0 else " "
        marker1 = ">" if self.selected == 1 else " "
        self.display.draw_text("{}Volume: {}".format(marker0, self.volume), 0, 14)
        self.display.draw_text("{}Contrast: {}".format(marker1, self.contrast), 0, 26)
        self.display.draw_text("L/R adjust", 0, 46)
        self.display.draw_text("O save, E back", 0, 56)
        self.display.refresh()

    def _adjust(self, direction):
        if self.selected == 0:
            self.volume = max(0, min(100, self.volume + (5 * direction)))
            self.audio.set_volume(self.volume)
        elif self.selected == 1:
            self.contrast = max(0, min(63, self.contrast + direction))
            self.display.set_contrast(self.contrast)

    def _persist(self):
        self.storage.save({"volume": self.volume, "contrast": self.contrast})
