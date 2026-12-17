from core.plugin import Plugin as BasePlugin

class Plugin(BasePlugin):
    name = "tools"
    version = "0.1.0"
    contract = ">=0.1.0"
    requires = []

    def start(self, core):
        self.core = core
        self.notes = []
        print("[tools] готов")

    def time(self):
        import datetime
        return datetime.datetime.now().strftime("%H:%M:%S")

    def random_num(self, a=1, b=100):
        import random
        return random.randint(a, b)

    def calc(self, expr):
        return eval(expr)  # потом заменишь на безопасный парсер

    def note(self, text):
        self.notes.append(text)
        self.core.events.emit("note_added", text)
        return f"Заметка добавлена: {text}"

    def notes_list(self):
        return self.notes

    def stop(self):
        print("[tools] остановлен")