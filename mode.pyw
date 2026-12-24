from enum import Enum

class Mode(Enum):
    POMODORO = (25, "🍅", "Work", "red")
    IP = (25, "🧩", "Work", "red")
    RAINBOW = (25, "🌈", "Work", "magenta")
    TEN = (10, "🔟", "Work", "blue")
    BREAK = (5, "🏝", "Break", "green")

    def __init__(self, minutes, emoji, text, bg):
        self.minutes = minutes
        self.emoji = emoji
        self.text = text
        self.bg = bg
    def is_work(self):
        return self != Mode.BREAK
