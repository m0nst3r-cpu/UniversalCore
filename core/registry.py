class Registry:
    """Хранилище плагинов."""

    def __init__(self):
        self.plugins = {}

    def register(self, plugin):
        if plugin.name in self.plugins:
            raise ValueError("Плагин уже зарегистрирован")

        self.plugins[plugin.name] = plugin

    def get(self, name):
        return self.plugins.get(name)

    def all(self):
        return list(self.plugins.values())

    def unregister(self, name):
        return self.plugins.pop(name, None)