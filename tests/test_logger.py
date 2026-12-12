"""Тесты setup_logging: настройка логирования."""
import logging

import pytest

from src.utils.logger import setup_logging


class TestSetupLogging:
    """Тесты setup_logging."""

    def setup_method(self):
        """Сброс логгеров перед каждым тестом."""
        logging.shutdown()
        # Убираем все handlers у root logger
        root = logging.getLogger()
        for h in root.handlers[:]:
            root.removeHandler(h)
        root.setLevel(logging.WARNING)

    def test_setup_default(self):
        """Вызов без аргументов — уровень INFO."""
        setup_logging()
        root = logging.getLogger()
        assert root.level == logging.INFO

    def test_setup_with_info(self):
        """Уровень INFO."""
        setup_logging("INFO")
        assert logging.getLogger().level == logging.INFO

    def test_setup_with_debug(self):
        """Уровень DEBUG."""
        setup_logging("DEBUG")
        assert logging.getLogger().level == logging.DEBUG

    def test_setup_with_warning(self):
        """Уровень WARNING."""
        setup_logging("WARNING")
        assert logging.getLogger().level == logging.WARNING

    def test_setup_with_error(self):
        """Уровень ERROR."""
        setup_logging("ERROR")
        assert logging.getLogger().level == logging.ERROR

    def test_setup_with_critical(self):
        """Уровень CRITICAL."""
        setup_logging("CRITICAL")
        assert logging.getLogger().level == logging.CRITICAL

    def test_setup_lowercase_level(self):
        """Уровень в нижнем регистре — приводится к верхнему."""
        setup_logging("debug")
        assert logging.getLogger().level == logging.DEBUG

    def test_setup_mixedcase_level(self):
        """Смешанный регистр — приводится к верхнему."""
        setup_logging("Info")
        assert logging.getLogger().level == logging.INFO

    def test_setup_invalid_level_defaults_to_info(self):
        """Неизвестный уровень → INFO (fallback)."""
        setup_logging("UNKNOWN_LEVEL")
        assert logging.getLogger().level == logging.INFO

    def test_setup_empty_string_defaults_to_info(self):
        """Пустая строка → INFO (fallback)."""
        setup_logging("")
        assert logging.getLogger().level == logging.INFO

    def test_handler_is_stream_handler(self):
        """Устанавливается StreamHandler на stdout."""
        setup_logging()
        root = logging.getLogger()
        assert len(root.handlers) >= 1
        assert any(isinstance(h, logging.StreamHandler) for h in root.handlers)

    def test_handler_uses_stdout(self):
        """StreamHandler пишет в sys.stdout."""
        import sys
        setup_logging()
        root = logging.getLogger()
        stream_handlers = [
            h for h in root.handlers
            if isinstance(h, logging.StreamHandler)
        ]
        assert any(h.stream is sys.stdout for h in stream_handlers)

    def test_format_applied(self):
        """Формат лога: [YYYY-MM-DD HH:MM:SS] LEVEL: message."""
        setup_logging()
        root = logging.getLogger()
        handler = root.handlers[0]
        assert handler.formatter is not None
        fmt = handler.formatter._fmt
        assert "%(asctime)s" in fmt
        assert "%(levelname)s" in fmt
        assert "%(message)s" in fmt

    def test_datefmt_applied(self):
        """Формат даты: %Y-%m-%d %H:%M:%S."""
        setup_logging()
        root = logging.getLogger()
        handler = root.handlers[0]
        assert handler.formatter.datefmt == "%Y-%m-%d %H:%M:%S"

    def test_force_replaces_handlers(self):
        """force=True заменяет существующие handlers."""
        root = logging.getLogger()
        # Добавим «старый» handler
        old = logging.NullHandler()
        root.addHandler(old)
        setup_logging()
        assert old not in root.handlers
        assert len(root.handlers) == 1

    def test_idempotent(self):
        """Повторный вызов не дублирует handlers."""
        setup_logging()
        setup_logging()
        assert len(logging.getLogger().handlers) == 1