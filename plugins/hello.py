
from core.plugin import Plugin as BasePlugin


class Plugin(BasePlugin):
    name = "hello"
    version = "1.0.0"
    contract = ">=0.1.0"

    def start(self, core):
        print("Привет! TEST")

    def stop(self):
        print("Плагин hello остановлен.")
