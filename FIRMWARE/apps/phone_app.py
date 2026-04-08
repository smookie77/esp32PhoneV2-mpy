"""Basic phone app for dial and hangup flows."""


class PhoneApp:
    def __init__(self, gsm_service, display_service):
        self.gsm = gsm_service
        self.display = display_service
        self.active = False
        self.number = ""
        self.calling = False
        self.incoming = ""

    def open(self):
        self.open_dialer()

    def close(self):
        self.active = False

    def update(self):
        return

    def open_dialer(self):
        self.active = True
        self.render()

    def input_number(self, value):
        if len(self.number) < 20:
            self.number += value

    def start_call(self):
        if not self.number:
            return
        self.gsm.call(self.number)
        self.calling = True

    def handle_incoming_call(self, line):
        self.incoming = line
        self.active = True
        self.render()

    def in_call_ui(self):
        self.display.clear()
        self.display.draw_text("IN CALL", 0, 0)
        self.display.draw_text(self.number or "Unknown", 0, 16)
        self.display.draw_text("E = Hangup", 0, 56)
        self.display.refresh()

    def handle_key(self, key):
        if not self.active:
            return

        if key in "0123456789*#":
            self.input_number(key)
        elif key == "L":
            self.number = self.number[:-1]
        elif key in ("C", "O"):
            self.start_call()
        elif key == "E":
            self.gsm.hangup()
            self.calling = False

        self.render()

    def render(self):
        if not self.active:
            return
        if self.calling:
            self.in_call_ui()
            return

        self.display.clear()
        self.display.draw_text("PHONE", 0, 0)
        self.display.draw_text("No: {}".format(self.number), 0, 16)
        if self.incoming:
            self.display.draw_text("Incoming...", 0, 28)
        self.display.draw_text("C/O call, L del", 0, 46)
        self.display.draw_text("E back/hangup", 0, 56)
        self.display.refresh()
