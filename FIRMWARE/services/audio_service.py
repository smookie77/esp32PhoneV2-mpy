"""Audio service built on MAX98357A output and PCM1809 input drivers."""


class AudioService:
    name = "audio"

    def __init__(self, output_driver, input_driver, event_bus=None):
        self.output_driver = output_driver
        self.input_driver = input_driver
        self.event_bus = event_bus
        self._stream_source = None
        self._recording = False

    def init(self):
        self.output_driver.init()
        self.input_driver.init()
        self.output_driver.start()

    def update(self):
        if self._stream_source:
            chunk = self._stream_source()
            if chunk:
                self.output_driver.write(chunk)

    def play_stream(self, source):
        self._stream_source = source
        if self.event_bus:
            self.event_bus.emit("audio_play", None)

    def stop(self):
        self._stream_source = None
        self.output_driver.stop()
        if self.event_bus:
            self.event_bus.emit("audio_stop", None)

    def record_start(self):
        self._recording = True
        self.input_driver.start()
        if self.event_bus:
            self.event_bus.emit("audio_record_start", None)

    def record_stop(self):
        self._recording = False
        self.input_driver.stop()
        if self.event_bus:
            self.event_bus.emit("audio_record_stop", None)

    def set_volume(self, level):
        return self.output_driver.set_volume(level)
