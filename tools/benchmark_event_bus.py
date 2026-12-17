"""Отдельный бенчмарк EventBus. Запуск: python tools/benchmark_event_bus.py"""

import sys
import time
from pathlib import Path

# Добавляем корень проекта в путь импорта при прямом запуске файла.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.event_bus import EventBus


def run_benchmark(event_count=100_000, handler_count=5):
    calls = [0]
    bus = EventBus()

    def handler(data):
        calls[0] += 1

    for _ in range(handler_count):
        bus.on("benchmark", handler)

    started = time.perf_counter()
    for number in range(event_count):
        bus.emit("benchmark", number)
    elapsed = time.perf_counter() - started

    total_calls = event_count * handler_count
    events_per_second = event_count / elapsed if elapsed else 0
    calls_per_second = total_calls / elapsed if elapsed else 0

    print("Universal Core — EventBus benchmark")
    print(f"Событий: {event_count:,}")
    print(f"Обработчиков на событие: {handler_count}")
    print(f"Вызовов обработчиков: {calls[0]:,}")
    print(f"Время: {elapsed:.4f} сек.")
    print(f"Событий в секунду: {events_per_second:,.0f}")
    print(f"Вызовов обработчиков в секунду: {calls_per_second:,.0f}")


if __name__ == "__main__":
    run_benchmark()
