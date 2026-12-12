"""Тесты BinancePriceStream: только создание объекта."""
import pytest
from datetime import datetime, timezone

from src.data.stream import BinancePriceStream, PriceUpdate


class TestBinancePriceStreamCreation:
    """Тесты создания объекта BinancePriceStream."""

    def test_create_with_defaults(self):
        """Объект создаётся без callback."""
        stream = BinancePriceStream(
            symbols=["ethusdt", "btcusdt"],
            ws_url="wss://fstream.binance.com/market",
        )
        assert stream is not None
        assert stream._on_price is None

    def test_create_with_callback(self):
        """Объект создаётся с callback."""
        async def fake_handler(update):
            pass
        stream = BinancePriceStream(
            symbols=["ethusdt"],
            ws_url="wss://example.com",
            on_price=fake_handler,
        )
        assert stream._on_price is fake_handler

    def test_symbols_lowercased(self):
        """Символы приводятся к lower-case."""
        stream = BinancePriceStream(
            symbols=["ETHUSDT", "BTCUSDT"],
            ws_url="wss://example.com",
        )
        assert stream._symbols == ["ethusdt", "btcusdt"]

    def test_mixed_case_symbols(self):
        """Смешанный регистр приводится к lower-case."""
        stream = BinancePriceStream(
            symbols=["EthUsdt", "BtcUsdt"],
            ws_url="wss://example.com",
        )
        assert stream._symbols == ["ethusdt", "btcusdt"]

    def test_ws_url_trailing_slash_stripped(self):
        """Хвостовой / убирается из ws_url."""
        stream = BinancePriceStream(
            symbols=["ethusdt"],
            ws_url="wss://example.com/",
        )
        assert stream._ws_url == "wss://example.com"

    def test_ws_url_without_trailing_slash(self):
        """URL без / остаётся как есть."""
        stream = BinancePriceStream(
            symbols=["ethusdt"],
            ws_url="wss://example.com",
        )
        assert stream._ws_url == "wss://example.com"

    def test_running_is_false_on_creation(self):
        """_running = False при создании."""
        stream = BinancePriceStream(
            symbols=["ethusdt"],
            ws_url="wss://example.com",
        )
        assert stream._running is False

    def test_reconnect_delay_initial(self):
        """_reconnect_delay = 1.0 при создании."""
        stream = BinancePriceStream(
            symbols=["ethusdt"],
            ws_url="wss://example.com",
        )
        assert stream._reconnect_delay == 1.0

    def test_empty_symbols(self):
        """Пустой список символов — объект создаётся."""
        stream = BinancePriceStream(
            symbols=[],
            ws_url="wss://example.com",
        )
        assert stream._symbols == []

    def test_single_symbol(self):
        """Один символ — объект создаётся."""
        stream = BinancePriceStream(
            symbols=["ethusdt"],
            ws_url="wss://example.com",
        )
        assert stream._symbols == ["ethusdt"]

    def test_many_symbols(self):
        """Много символов — все сохраняются."""
        symbols = [f"symbol{i}" for i in range(10)]
        stream = BinancePriceStream(
            symbols=symbols,
            ws_url="wss://example.com",
        )
        assert len(stream._symbols) == 10

    def test_two_instances_are_independent(self):
        """Два объекта не разделяют состояние."""
        a = BinancePriceStream(["ethusdt"], "wss://a.com")
        b = BinancePriceStream(["btcusdt"], "wss://b.com")
        assert a._symbols != b._symbols
        assert a._ws_url != b._ws_url

    def test_set_callback_on_price(self):
        """set_callback_on_price устанавливает callback."""
        stream = BinancePriceStream(["ethusdt"], "wss://example.com")
        async def handler(update):
            pass
        stream.set_callback_on_price(handler)
        assert stream._on_price is handler

    def test_set_callback_overwrites(self):
        """Повторный set_callback_on_price перезаписывает."""
        stream = BinancePriceStream(["ethusdt"], "wss://example.com")
        async def h1(update): pass
        async def h2(update): pass
        stream.set_callback_on_price(h1)
        stream.set_callback_on_price(h2)
        assert stream._on_price is h2

    def test_priceupdate_is_dataclass(self):
        """PriceUpdate — dataclass с ожидаемыми полями."""
        now = datetime.now(timezone.utc)
        update = PriceUpdate(
            symbol="ethusdt",
            price=3400.0,
            timestamp=now,
        )
        assert update.symbol == "ethusdt"
        assert update.price == 3400.0
        assert update.timestamp == now

    def test_priceupdate_price_is_float(self):
        """PriceUpdate.price — float."""
        update = PriceUpdate("ethusdt", 3400.0, datetime.now(timezone.utc))
        assert isinstance(update.price, float)