"""Основная логика Universal Core."""

import importlib
import json
import re
import threading
from pathlib import Path

from core.event_bus import EventBus
from core.logging_config import setup_logging
from core.registry import Registry


class Lifecycle:
    """Управление запуском и остановкой плагинов."""

    def __init__(self, core):
        self.core = core

    def load(self, plugin):
        try:
            for field in ("name", "version", "contract", "start", "stop"):
                if not hasattr(plugin, field):
                    raise ValueError(f"У плагина отсутствует поле: {field}")

            if not isinstance(plugin.name, str) or not plugin.name:
                raise ValueError("Имя плагина должно быть непустой строкой")

            if not self.core.check_contract(plugin.contract):
                raise ValueError("Несовместимый контракт ядра")

            dependencies = self.core.get_dependencies(plugin)
            for dependency in dependencies:
                if self.core.registry.get(dependency) is None:
                    raise ValueError(f"Зависимость '{dependency}' не загружена")

            self.core.registry.register(plugin)
            try:
                plugin.start(self.core)
            except Exception:
                self.core.registry.unregister(plugin.name)
                raise

            self.core.logger.info("Плагин '%s' запущен (версия %s)", plugin.name, plugin.version)
            return True

        except Exception:
            self.core.logger.exception("Не удалось загрузить плагин")
            return False

    def stop(self, name):
        plugin = self.core.registry.get(name)
        if plugin is None:
            self.core.logger.warning("Нельзя остановить: плагин '%s' не найден", name)
            return False

        try:
            plugin.stop()
        except Exception:
            self.core.logger.exception("Ошибка при остановке плагина '%s'", name)
        finally:
            self.core.registry.unregister(name)

        self.core.logger.info("Плагин '%s' остановлен", name)
        return True


class Core:
    """Тонкое ядро управления плагинами и событиями."""

    version = "0.1.3"

    def __init__(self):
        self.base_path = Path(__file__).resolve().parent.parent
        self.logger = setup_logging(self.base_path)
        self.registry = Registry()
        self.events = EventBus(self.logger)
        self.lifecycle = Lifecycle(self)
        # Событие позволяет ждать остановки без пустого цикла и нагрузки на процессор.
        self._shutdown_event = threading.Event()
        self._started = False
        self._shutdown = False

    @staticmethod
    def get_dependencies(plugin):
        dependencies = getattr(plugin, "dependencies", ())
        if not isinstance(dependencies, (list, tuple, set)):
            raise ValueError("dependencies должен быть списком, кортежем или множеством")
        if any(not isinstance(item, str) or not item for item in dependencies):
            raise ValueError("Каждая зависимость должна быть непустым именем плагина")
        if plugin.name in dependencies:
            raise ValueError("Плагин не может зависеть от самого себя")
        return tuple(dependencies)

    def check_contract(self, contract):
        """Проверяет поддерживаемый формат контракта >=X.Y.Z."""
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

    def call(self, plugin_name, method, *args, **kwargs):
        try:
            plugin = self.registry.get(plugin_name)
            if plugin is None:
                raise ValueError(f"Плагин '{plugin_name}' не найден")

            function = getattr(plugin, method)
            if not callable(function):
                raise TypeError(f"'{method}' не является методом плагина")
            return function(*args, **kwargs)
        except Exception:
            self.logger.exception("Ошибка вызова '%s.%s'", plugin_name, method)
            return None

    def load_plugins(self):
        """Импортирует плагины и загружает их с учётом зависимостей."""
        config_path = self.base_path / "config.json"
        try:
            with config_path.open("r", encoding="utf-8") as file:
                config = json.load(file)
        except Exception:
            self.logger.exception("Не удалось прочитать config.json")
            return

        plugin_names = config.get("plugins", []) if isinstance(config, dict) else None
        if not isinstance(plugin_names, list):
            self.logger.error("Поле 'plugins' в config.json должно быть списком")
            return

        candidates = {}
        for plugin_name in plugin_names:
            if not isinstance(plugin_name, str) or not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", plugin_name):
                self.logger.error("Пропущено некорректное имя плагина: %r", plugin_name)
                continue
            if plugin_name in candidates:
                self.logger.warning("Плагин '%s' указан в конфиге несколько раз", plugin_name)
                continue
            try:
                module = importlib.import_module(f"plugins.{plugin_name}")
                plugin_class = getattr(module, "Plugin")
                plugin = plugin_class()
                if not isinstance(plugin.name, str) or not plugin.name:
                    raise ValueError("У плагина некорректное имя")
                if plugin.name != plugin_name:
                    raise ValueError(
                        f"Имя в конфиге '{plugin_name}' не совпадает "
                        f"с именем плагина '{plugin.name}'"
                    )
                if plugin.name in candidates:
                    raise ValueError(f"Повторяется имя плагина '{plugin.name}'")
                candidates[plugin.name] = plugin
            except Exception:
                self.logger.exception("Не удалось подготовить плагин '%s'", plugin_name)

        states = {}  # 0 — не проверен, 1 — проверяется, 2 — успешно обработан, -1 — ошибка

        def load_with_dependencies(plugin_name, chain=None):
            chain = chain or []
            state = states.get(plugin_name, 0)
            if state == 2:
                return self.registry.get(plugin_name) is not None
            if state == -1:
                return False
            if state == 1:
                cycle = " -> ".join(chain + [plugin_name])
                self.logger.error("Обнаружена циклическая зависимость: %s", cycle)
                states[plugin_name] = -1
                return False

            plugin = candidates.get(plugin_name)
            if plugin is None:
                if self.registry.get(plugin_name) is not None:
                    return True
                self.logger.error("Не найдена зависимость '%s'", plugin_name)
                states[plugin_name] = -1
                return False

            states[plugin_name] = 1
            try:
                dependencies = self.get_dependencies(plugin)
            except Exception:
                self.logger.exception("Некорректные зависимости плагина '%s'", plugin_name)
                states[plugin_name] = -1
                return False

            for dependency in dependencies:
                if not load_with_dependencies(dependency, chain + [plugin_name]):
                    self.logger.error(
                        "Плагин '%s' пропущен: зависимость '%s' недоступна",
                        plugin_name,
                        dependency,
                    )
                    states[plugin_name] = -1
                    return False

            success = self.load(plugin)
            states[plugin_name] = 2 if success else -1
            return success

        for plugin_name in candidates:
            load_with_dependencies(plugin_name)

    def startup(self):
        """Проверяет компоненты и загружает плагины."""
        if self._started:
            self.logger.warning("Ядро уже запущено")
            return True

        self.logger.info("=" * 35)
        self.logger.info("UNIVERSAL CORE %s", self.version)
        self.logger.info("Запуск ядра")

        try:
            assert isinstance(self.registry, Registry)
            assert isinstance(self.events, EventBus)
            assert isinstance(self.lifecycle, Lifecycle)
            self.logger.info("Проверка компонентов: OK")
        except Exception:
            self.logger.exception("Проверка компонентов не пройдена")
            return False

        self.load_plugins()
        self._started = True
        self.logger.info("Активных плагинов: %s", len(self.registry.all()))
        self.logger.info("Ядро запущено и ожидает остановки")
        self.logger.info("=" * 35)
        return True

    def request_shutdown(self):
        """Запрашивает завершение постоянного режима работы ядра."""
        self.logger.info("Получен запрос на остановку ядра")
        self._shutdown_event.set()

    def run(self):
        """Запускает ядро и ждёт запроса на остановку."""
        if not self.startup():
            return False

        try:
            # После запуска ядра открывается встроенная командная строка управления.
            from core.command_line import CommandLine
            CommandLine(self).run()
        except KeyboardInterrupt:
            self.logger.info("Получен сигнал Ctrl+C")
            self.request_shutdown()

        return True

    def shutdown(self):
        """Останавливает плагины и завершает работу ядра."""
        if self._shutdown:
            return

        self._shutdown = True
        self._shutdown_event.set()

        # Останавливаем в обратном порядке, чтобы сначала выключались зависимые плагины.
        for plugin in reversed(self.registry.all()):
            self.stop(plugin.name)

        self._started = False
        self.logger.info("Работа Universal Core завершена")
