class Plugin:
    """Базовый класс плагина Universal Core.

    Один плагин может содержать сколько угодно связанных функций и классов.
    Зависимости указываются именами других плагинов.
    """

    name = "unnamed"
    version = "0.1.0"
    contract = ">=0.1.0"
    dependencies = ()
    author = ""
    description = ""
    priority = 0

    def start(self, core):
        """Вызывается при запуске плагина."""
        pass

    def stop(self):
        """Вызывается при остановке плагина."""
        pass
