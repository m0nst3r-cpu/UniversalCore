"""Настройка единого логирования Universal Core."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logging(base_path: Path) -> logging.Logger:
    """Создаёт общий логгер для ядра и плагинов."""
    logger = logging.getLogger("universal_core")
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    # Не добавляем обработчики повторно, если Core создаётся несколько раз.
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    try:
        log_dir = base_path / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_dir / "universal_core.log",
            maxBytes=1_000_000,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as error:
        logger.warning("Не удалось создать файл журнала: %s", error)

    return logger
