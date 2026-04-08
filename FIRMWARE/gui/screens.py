"""Screen model builders."""


def status_screen(title, lines):
    return {
        "title": title,
        "lines": list(lines),
    }


def menu_screen(title, items, selected):
    return {
        "title": title,
        "items": list(items),
        "selected": selected,
    }
