"""UI helper primitives used by apps."""


class UICore:
    def __init__(self, display_service):
        self.display = display_service

    def show_title(self, title, subtitle=""):
        self.display.clear()
        self.display.draw_text(str(title), 0, 0)
        if subtitle:
            self.display.draw_text(str(subtitle), 0, 12)
        self.display.refresh()

    def show_list(self, title, items, selected_index=0):
        self.display.draw_menu(title, items, selected_index)
        self.display.refresh()
