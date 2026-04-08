"""Music app scaffold with audio service hooks."""


class MusicApp:
    def __init__(self, display_service, audio_service):
        self.display = display_service
        self.audio = audio_service
        self.active = False
        self.playing = False

    def open(self):
        self.active = True
        self.render()

    def close(self):
        self.active = False

    def update(self):
        return

    def handle_key(self, key):
        if not self.active:
            return

        if key == "O":
            self.playing = not self.playing
            if not self.playing:
                self.audio.stop()
        self.render()

    def render(self):
        if not self.active:
            return
        self.display.clear()
        self.display.draw_text("MUSIC", 0, 0)
        self.display.draw_text("Status: {}".format("PLAY" if self.playing else "STOP"), 0, 14)
        self.display.draw_text("O toggle", 0, 56)
        self.display.refresh()
