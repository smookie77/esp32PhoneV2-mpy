"""Basic SMS app with compose and list hooks."""


class SMSApp:
    def __init__(self, gsm_service, display_service):
        self.gsm = gsm_service
        self.display = display_service
        self.active = False

        self.messages = []
        self.recipient = ""
        self.compose_text_value = ""
        self.mode = "list"

    def open(self):
        self.active = True
        self.mode = "list"
        self.render()

    def close(self):
        self.active = False

    def update(self):
        return

    def list_messages(self):
        self.gsm.list_sms()
        self.mode = "list"

    def open_message(self, index):
        if 0 <= index < len(self.messages):
            self.mode = "read"

    def compose(self):
        self.mode = "compose"
        if not self.recipient:
            self.recipient = ""
        self.compose_text_value = ""

    def send(self):
        if not self.recipient or not self.compose_text_value:
            return
        self.gsm.send_sms(self.recipient, self.compose_text_value)
        self.mode = "list"

    def handle_key(self, key):
        if not self.active:
            return

        if self.mode == "list":
            if key == "O":
                self.compose()
            elif key == "D":
                self.list_messages()
        elif self.mode == "compose":
            if key in "0123456789":
                if not self.recipient or self.compose_text_value:
                    self.compose_text_value += key
                else:
                    self.recipient += key
            elif key in "*#":
                self.compose_text_value += key
            elif key == "L":
                self.compose_text_value = self.compose_text_value[:-1]
            elif key == "U" and self.compose_text_value:
                self.recipient += self.compose_text_value
                self.compose_text_value = ""
            elif key == "C":
                self.send()

        self.render()

    def render(self):
        if not self.active:
            return

        self.display.clear()
        self.display.draw_text("SMS", 0, 0)

        if self.mode == "list":
            self.display.draw_text("O compose", 0, 14)
            self.display.draw_text("D refresh list", 0, 26)
            self.display.draw_text("Msgs: {}".format(len(self.messages)), 0, 38)
        elif self.mode == "compose":
            self.display.draw_text("To: {}".format(self.recipient), 0, 14)
            self.display.draw_text("Txt: {}".format(self.compose_text_value), 0, 26)
            self.display.draw_text("C send, L del", 0, 46)
            self.display.draw_text("U move txt->to", 0, 56)
        else:
            self.display.draw_text("Open message", 0, 14)

        self.display.refresh()
