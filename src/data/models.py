"""SQLAlchemy модели."""
from datetime import datetime
from typing import List

from sqlalchemy import String, Float, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


class Symbol(Base):
    __tablename__ = "symbols"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    prices: Mapped[List["PricePoint"]] = relationship(
        back_populates="symbol", cascade="all, delete-orphan"
    )


class PricePoint(Base):
    __tablename__ = "price_points"

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol_id: Mapped[int] = mapped_column(
        ForeignKey("symbols.id", ondelete="CASCADE"), index=True
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    log_price: Mapped[float] = mapped_column(Float, nullable=False)

    symbol: Mapped["Symbol"] = relationship(back_populates="prices")

    __table_args__ = (Index("idx_symbol_time", "symbol_id", "timestamp"),)


class BetaEstimate(Base):
    __tablename__ = "beta_estimates"

    id: Mapped[int] = mapped_column(primary_key=True)
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    base_symbol_id: Mapped[int] = mapped_column(ForeignKey("symbols.id"))
    reference_symbol_id: Mapped[int] = mapped_column(ForeignKey("symbols.id"))
    beta: Mapped[float] = mapped_column(Float, nullable=False)
    alpha: Mapped[float] = mapped_column(Float, nullable=False)
    r_squared: Mapped[float] = mapped_column(Float, nullable=False)
    n_samples: Mapped[int] = mapped_column(Integer, nullable=False)
    window_days: Mapped[int] = mapped_column(Integer, nullable=False)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol_id: Mapped[int] = mapped_column(ForeignKey("symbols.id"), index=True)
    triggered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    independent_change_percent: Mapped[float] = mapped_column(Float)
    raw_eth_change_percent: Mapped[float] = mapped_column(Float)
    raw_btc_change_percent: Mapped[float] = mapped_column(Float)
    beta_used: Mapped[float] = mapped_column(Float)
    direction: Mapped[str] = mapped_column(String(4))
    threshold_used: Mapped[float] = mapped_column(Float, nullable=False)