class Plugin:
    """Базовый класс любого плагина."""

    name = "unnamed"
    version = "0.1.0"
    contract = ">=0.1.0"

    def start(self, core):
        pass

    def stop(self):
        pass