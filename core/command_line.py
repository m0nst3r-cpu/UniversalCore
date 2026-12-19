"""Интерактивная командная строка Universal Core."""

import importlib
import shlex


class CommandLine:
    """Принимает команды для управления ядром и загруженными плагинами."""

    def __init__(self, core):
        self.core = core

    def run(self):
        """Запускает цикл ввода команд до команды exit или shutdown."""
        self.core.logger.info("Командная строка запущена. Введите 'help' для списка команд.")

        while not self.core._shutdown_event.is_set():
            try:
                line = input("UniversalCore> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                self.core.request_shutdown()
                break

            if not line:
                continue

            try:
                parts = shlex.split(line)
            except ValueError as error:
                print(f"Ошибка разбора команды: {error}")
                continue

            command, *args = parts
            if not self.execute(command.lower(), args):
                break

    def execute(self, command, args):
        """Выполняет одну команду. False означает завершение консоли."""
        if command == "help":
            print(
                "Команды Universal Core:\n"
                "  help                         — список команд\n"
                "  status                       — состояние ядра\n"
                "  plugins                      — список загруженных плагинов\n"
                "  plugin start <имя>           — загрузить плагин из папки plugins\n"
                "  plugin stop <имя>            — остановить плагин\n"
                "  plugin call <имя> <метод>    — вызвать метод плагина\n"
                "  plugin info <имя>            — информация о плагине\n"
                "  plugin reload <имя>          — перезапуск плагина\n"
                "  exit                         — завершить работу ядра"
            )
        elif command == "status":
            print(f"Версия: {self.core.version}")
            print(f"Ядро запущено: {'да' if self.core._started else 'нет'}")
            print(f"Активных плагинов: {len(self.core.registry.all())}")
        elif command == "plugins":
            plugins = self.core.registry.all()
            if not plugins:
                print("Загруженных плагинов нет.")
            else:
                for plugin in plugins:
                    print(f"- {plugin.name} (версия {plugin.version})")
        elif command == "plugin":
            self._plugin_command(args)
        elif command == "exit":
            self.core.request_shutdown()
            return False
        else:
            print(f"Неизвестная команда: {command}. Введите 'help'.")

        return True

    def _plugin_command(self, args):
        if not args:
            print("Использование: plugin start|stop|call ...")
            return

        action, *values = args
        if action == "info" and len(values) == 1:
            info = self.core.plugin_info(values[0])
            print(info if info is not None else "Плагин не найден.")
        elif action == "reload" and len(values) == 1:
            print("Перезапущен." if self.core.reload(values[0]) else "Не удалось перезапустить; см. журнал.")
        elif action == "stop" and len(values) == 1:
            self.core.stop(values[0])
        elif action == "start" and len(values) == 1:
            self._start_plugin(values[0])
        elif action == "call" and len(values) >= 2:
            plugin_name, method, *method_args = values
            result = self.core.call(plugin_name, method, *method_args)
            if result is not None:
                print(result)
        else:
            print("Использование:")
            print("  plugin start <имя>")
            print("  plugin stop <имя>")
            print("  plugin call <имя> <метод> [аргументы...]")

    def _start_plugin(self, name):
        """Импортирует и загружает указанный плагин."""
        if self.core.registry.get(name) is not None:
            print(f"Плагин '{name}' уже загружен.")
            return

        try:
            module = importlib.import_module(f"plugins.{name}")
            plugin_class = getattr(module, "Plugin")
            plugin = plugin_class()
            if plugin.name != name:
                raise ValueError("Имя плагина не совпадает с именем модуля")
            if not self.core.load(plugin):
                print(f"Не удалось загрузить плагин '{name}'. Подробности — в журнале.")
        except Exception:
            self.core.logger.exception("Не удалось запустить плагин '%s' из командной строки", name)
            print(f"Не удалось запустить плагин '{name}'. Подробности — в журнале.")
