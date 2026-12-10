"""Тесты DatabaseManager и репозиториев: только создание объекта."""
import pytest
from unittest.mock import AsyncMock, MagicMock

from src.data.database import (
    DatabaseManager,
    SymbolRepository,
    BetaRepository,
    AlertRepository,
)


class TestDatabaseManagerCreation:
    """Тесты создания DatabaseManager."""

    def test_create_with_url(self):
        """Объект создаётся с переданным URL."""
        db = DatabaseManager("postgresql+asyncpg://user:pass@localhost/db")
        assert db is not None

    def test_url_stored(self):
        """URL сохраняется в _database_url."""
        url = "postgresql+asyncpg://user:pass@localhost/db"
        db = DatabaseManager(url)
        assert db._database_url == url

    def test_engine_is_none_on_creation(self):
        """_engine = None до connect()."""
        db = DatabaseManager("postgresql+asyncpg://user:pass@localhost/db")
        assert db._engine is None

    def test_session_factory_is_none_on_creation(self):
        """_session_factory = None до connect()."""
        db = DatabaseManager("postgresql+asyncpg://user:pass@localhost/db")
        assert db._session_factory is None

    def test_session_raises_without_connect(self):
        """session() без connect() → RuntimeError."""
        db = DatabaseManager("postgresql+asyncpg://user:pass@localhost/db")
        with pytest.raises(RuntimeError, match="Database not connected"):
            async def _test():
                async with db.session() as s:
                    pass
            import asyncio
            asyncio.run(_test())

    def test_two_instances_are_independent(self):
        """Два объекта не разделяют состояние."""
        a = DatabaseManager("postgresql+asyncpg://a")
        b = DatabaseManager("postgresql+asyncpg://b")
        assert a._database_url != b._database_url
        assert a._engine is None
        assert b._engine is None


class TestSymbolRepositoryCreation:
    """Тесты создания SymbolRepository."""

    def test_create_with_db(self):
        """Объект создаётся с DatabaseManager."""
        db = MagicMock()
        repo = SymbolRepository(db)
        assert repo is not None

    def test_db_stored(self):
        """_db сохраняется."""
        db = MagicMock()
        repo = SymbolRepository(db)
        assert repo._db is db

    def test_two_instances_are_independent(self):
        """Два репозитория не разделяют состояние."""
        db1 = MagicMock()
        db2 = MagicMock()
        a = SymbolRepository(db1)
        b = SymbolRepository(db2)
        assert a._db is not b._db


class TestBetaRepositoryCreation:
    """Тесты создания BetaRepository."""

    def test_create_with_db(self):
        """Объект создаётся с DatabaseManager."""
        db = MagicMock()
        repo = BetaRepository(db)
        assert repo is not None

    def test_db_stored(self):
        """_db сохраняется."""
        db = MagicMock()
        repo = BetaRepository(db)
        assert repo._db is db

    def test_two_instances_are_independent(self):
        """Два репозитория не разделяют состояние."""
        a = BetaRepository(MagicMock())
        b = BetaRepository(MagicMock())
        assert a._db is not b._db


class TestAlertRepositoryCreation:
    """Тесты создания AlertRepository."""

    def test_create_with_db(self):
        """Объект создаётся с DatabaseManager."""
        db = MagicMock()
        repo = AlertRepository(db)
        assert repo is not None

    def test_db_stored(self):
        """_db сохраняется."""
        db = MagicMock()
        repo = AlertRepository(db)
        assert repo._db is db

    def test_two_instances_are_independent(self):
        """Два репозитория не разделяют состояние."""
        a = AlertRepository(MagicMock())
        b = AlertRepository(MagicMock())
        assert a._db is not b._db

    def test_save_alert_accepts_threshold_used(self):
        """save_alert принимает threshold_used (сигнатура корректна)."""
        import inspect
        sig = inspect.signature(AlertRepository.save_alert)
        assert "threshold_used" in sig.parameters