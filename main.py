"""Точка входа Universal Core для Windows и Linux."""

import signal

from core import Core


def main():
    core = Core()
    # SIGTERM доступен на Linux и в некоторых окружениях Windows.
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, lambda signum, frame: core.request_shutdown())
    try:
        core.run()
    except KeyboardInterrupt:
        core.logger.info("Получен сигнал Ctrl+C")
    finally:
        core.shutdown()


if __name__ == "__main__":
    main()
