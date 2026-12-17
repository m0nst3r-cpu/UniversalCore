import json
import importlib
import re
from pathlib import Path

from core.registry import Registry
from core.event_bus import EventBus


class Lifecycle:
    """Управление жизненным циклом плагинов."""

    def __init__(self, core):
        self.core = core

    def load(self, plugin):
        try:
            # Проверяем необходимые поля
            for field in ("name", "version", "contract", "start", "stop"):
                if not hasattr(plugin, field):
                    raise ValueError(f"Нет поля: {field}")

            # Проверяем совместимость
            if not self.core.check_contract(plugin.contract):
                raise ValueError("Несовместимый контракт")

            # Регистрируем плагин
            self.core.registry.register(plugin)

            try:
                plugin.start(self.core)
            except Exception:
                self.core.registry.unregister(plugin.name)
                raise

            print(f"[Plugin] Подключён: {plugin.name}")
            return True

        except Exception as error:
            print(f"[Plugin] Ошибка загрузки: {error}")
            return False

    def stop(self, name):
        plugin = self.core.registry.get(name)

        if plugin is None:
            return False

        try:
            plugin.stop()
        except Exception as error:
            print(f"[Plugin] Ошибка остановки: {error}")
        finally:
            self.core.registry.unregister(name)

        print(f"[Plugin] Отключён: {name}")
        return True


class Core:
    """Universal Core."""

    version = "0.1.0"

    def __init__(self):
        self.registry = Registry()
        self.events = EventBus()
        self.lifecycle = Lifecycle(self)

        self.base_path = Path(__file__).resolve().parent.parent

    def check_contract(self, contract):
        # Поддерживается формат >=версия
        if not isinstance(contract, str):
            return False

        if not re.fullmatch(r">=\d+(\.\d+)*", contract):
            return False

        required = tuple(map(int, contract[2:].split(".")))
        current = tuple(map(int, self.version.split(".")))

        size = max(len(required), len(current))

        required += (0,) * (size - len(required))
        current += (0,) * (size - len(current))

        return current >= required

    def load(self, plugin):
        return self.lifecycle.load(plugin)

    def stop(self, name):
        return self.lifecycle.stop(name)

    def call(self, plugin_name, method, *args):
        try:
            plugin = self.registry.get(plugin_name)

            if plugin is None:
                raise ValueError("Плагин не найден")

            function = getattr(plugin, method)

            if not callable(function):
                raise TypeError("Метод не существует")

            return function(*args)

        except Exception as error:
            print(f"[Core] Ошибка вызова: {error}")
            return None

    def load_plugins(self):
        # Читаем конфигурацию
        config_path = self.base_path / "config.json"

        try:
            with open(config_path, "r", encoding="utf-8") as file:
                config = json.load(file)

        except Exception as error:
            print(f"[Core] Ошибка конфигурации: {error}")
            return

        plugins = config.get("plugins", [])

        if not isinstance(plugins, list):
            print("[Core] Список плагинов некорректен")
            return

        if not plugins:
            print("[Core] Плагины не подключены")
            return

        # Загружаем плагины из папки plugins
        for plugin_name in plugins:
            try:
                if (
                    not isinstance(plugin_name, str)
                    or not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", plugin_name)
                ):
                    raise ValueError("Некорректное имя плагина")

                module = importlib.import_module(
                    f"plugins.{plugin_name}"
                )

                plugin_class = getattr(module, "Plugin")
                plugin = plugin_class()

                self.load(plugin)

            except Exception as error:
                print(
                    f"[Core] Не удалось подключить "
                    f"{plugin_name}: {error}"
                )

    def startup(self):
        print("=" * 35)
        print("       UNIVERSAL CORE")
        print("=" * 35)

        print(f"[Core] Версия: {self.version}")
        print("[Core] Запуск ядра...")

        # Проверяем компоненты ядра
        try:
            assert isinstance(self.registry, Registry)
            assert isinstance(self.events, EventBus)
            assert isinstance(self.lifecycle, Lifecycle)

            print("[Core] Проверка компонентов: OK")

        except Exception as error:
            print(f"[Core] Ошибка проверки: {error}")
            return

        # Подключаем плагины из конфигурации
        self.load_plugins()

        print(f"[Core] Активных плагинов: {len(self.registry.all())}")
        print("[Core] Работа завершена")
        print("=" * 35)

    def shutdown(self):
        # Останавливаем все загруженные плагины
        for plugin in self.registry.all():
            self.stop(plugin.name)