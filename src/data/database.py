"""Асинхронный менеджер БД и репозитории."""
from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncGenerator, Optional

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import (
    AsyncSession, AsyncEngine, async_sessionmaker, create_async_engine,
)

from src.data.models import Base, Symbol, BetaEstimate, Alert


class DatabaseManager:
    """Коннектор к Базе данных через SQLAlchemy."""
    def __init__(self, database_url: str):
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker | None = None
        self._database_url = database_url

    async def connect(self) -> None:
        self._engine = create_async_engine(
            self._database_url, pool_pre_ping=True
        )
        self._session_factory = async_sessionmaker(
            self._engine, class_=AsyncSession, expire_on_commit=False
        )
        async with self._engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def disconnect(self) -> None:
        if self._engine:
            await self._engine.dispose()

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        if not self._session_factory:
            raise RuntimeError("Database not connected")
        async with self._session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise


class SymbolRepository:
    def __init__(self, db: DatabaseManager):
        self._db = db

    async def get_or_create(self, name: str) -> int:
        async with self._db.session() as s:
            stmt = select(Symbol).where(Symbol.name == name.lower())
            res = await s.execute(stmt)
            sym = res.scalar_one_or_none()
            if sym is None:
                sym = Symbol(name=name.lower())
                s.add(sym)
                await s.flush()
            return sym.id


class BetaRepository:
    def __init__(self, db: DatabaseManager):
        self._db = db

    async def save_estimate(
        self, base_id: int, ref_id: int, beta: float, alpha: float,
        r_squared: float, n_samples: int, window_days: int,
    ) -> None:
        async with self._db.session() as s:
            s.add(BetaEstimate(
                base_symbol_id=base_id,
                reference_symbol_id=ref_id,
                beta=beta,
                alpha=alpha,
                r_squared=r_squared,
                n_samples=n_samples,
                window_days=window_days,
            ))


class AlertRepository:
    def __init__(self, db: DatabaseManager):
        self._db = db

    async def save_alert(
        self, symbol_id: int, independent_change: float,
        raw_eth_change: float, raw_btc_change: float,
        beta_used: float, direction: str, threshold_used: float
    ) -> None:
        async with self._db.session() as s:
            s.add(Alert(
                symbol_id=symbol_id,
                independent_change_percent=independent_change,
                raw_eth_change_percent=raw_eth_change,
                raw_btc_change_percent=raw_btc_change,
                beta_used=beta_used,
                direction=direction,
                threshold_used=threshold_used,
            ))