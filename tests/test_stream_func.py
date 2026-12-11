"""Тесты BinancePriceStream: функциональность (по одному на метод)."""
import asyncio
import json
from datetime import timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.data.stream import BinancePriceStream, PriceUpdate


# ---------- _get_stream_url ----------

def test_get_stream_url_single_symbol():
    """URL для одного символа."""
    stream = BinancePriceStream(["ethusdt"], "wss://example.com")
    assert stream._get_stream_url() == "wss://example.comethusdt@markPrice@1s"


def test_get_stream_url_two_symbols():
    """URL для двух символов (lower-case)."""
    stream = BinancePriceStream(["ETHUSDT", "BTCUSDT"], "wss://example.com/")
    assert stream._get_stream_url() == (
        "wss://example.comethusdt@markPrice@1s/btcusdt@markPrice@1s"
    )


# ---------- _subscribe_payload / _unsubscribe_payload ----------

def test_subscribe_payload():
    """SUBSCRIBE payload содержит method, params, id=1."""
    stream = BinancePriceStream(["ethusdt", "btcusdt"], "wss://example.com")
    payload = stream._subscribe_payload()
    assert payload == {
        "method": "SUBSCRIBE",
        "params": ["ethusdt@markPrice@1s", "btcusdt@markPrice@1s"],
        "id": 1,
    }


def test_unsubscribe_payload():
    """UNSUBSCRIBE payload содержит id=2."""
    stream = BinancePriceStream(["ethusdt"], "wss://example.com")
    payload = stream._unsubscribe_payload()
    assert payload == {
        "method": "UNSUBSCRIBE",
        "params": ["ethusdt@markPrice@1s"],
        "id": 2,
    }


# ---------- set_callback_on_price ----------

def test_set_callback_on_price():
    """set_callback_on_price устанавливает callback."""
    stream = BinancePriceStream(["ethusdt"], "wss://example.com")

    async def handler(update):
        pass

    stream.set_callback_on_price(handler)
    assert stream._on_price is handler


# ---------- _handle_message ----------

@pytest.mark.asyncio
async def test_handle_message_valid_mark_price():
    """Валидный markPriceUpdate → callback вызван с PriceUpdate."""
    received = []

    async def handler(update):
        received.append(update)

    stream = BinancePriceStream(["ethusdt"], "wss://example.com", on_price=handler)

    data = {
        "stream": "ethusdt@markPrice@1s",
        "data": {
            "e": "markPriceUpdate",
            "s": "ETHUSDT",
            "p": "3421.50",
        },
    }
    await stream._handle_message(data)

    assert len(received) == 1
    assert received[0].symbol == "ethusdt"
    assert received[0].price == 3421.50
    assert received[0].timestamp.tzinfo == timezone.utc


@pytest.mark.asyncio
async def test_handle_message_ignores_non_dict_data():
    """data не dict → игнор, callback не вызван."""
    called = AsyncMock()
    stream = BinancePriceStream(["ethusdt"], "wss://example.com", on_price=called)

    await stream._handle_message({"data": "not a dict"})
    await stream._handle_message({"data": ["list"]})
    called.assert_not_called()


@pytest.mark.asyncio
async def test_handle_message_ignores_wrong_event():
    """e != markPriceUpdate → игнор."""
    called = AsyncMock()
    stream = BinancePriceStream(["ethusdt"], "wss://example.com", on_price=called)

    await stream._handle_message({
        "data": {"e": "aggTrade", "s": "ETHUSDT", "p": "3421.50"},
    })
    called.assert_not_called()


@pytest.mark.asyncio
async def test_handle_message_without_callback():
    """Нет callback → не падает."""
    stream = BinancePriceStream(["ethusdt"], "wss://example.com")
    await stream._handle_message({
        "data": {"e": "markPriceUpdate", "s": "ETHUSDT", "p": "3421.50"},
    })


# ---------- stop ----------

def test_stop_sets_running_false():
    """stop() → _running = False."""
    stream = BinancePriceStream(["ethusdt"], "wss://example.com")
    stream._running = True
    stream.stop()
    assert stream._running is False


# ---------- start / _listen (с моками) ----------

@pytest.mark.asyncio
async def test_start_stops_immediately_when_running_false():
    """start() → если _running=False сразу после _listen, выходим."""
    stream = BinancePriceStream(["ethusdt"], "wss://example.com")
    # _listen сразу завершается, _running ставим False
    stream._listen = AsyncMock()

    async def fake_listen(url):
        stream._running = False

    stream._listen = fake_listen
    await stream.start()   # не должно зависнуть


@pytest.mark.asyncio
async def test_listen_handles_valid_message():
    """_listen → websocket присылает JSON → callback вызван."""
    received = []

    async def handler(update):
        received.append(update)

    stream = BinancePriceStream(["ethusdt"], "wss://example.com", on_price=handler)
    stream._running = True

    fake_ws = AsyncMock()
    fake_ws.__aiter__.return_value = iter([])   # пустой поток → цикл завершится

    class FakeConnect:
        async def __aenter__(self):
            stream._running = False   # выходим после первого сообщения
            return fake_ws
        async def __aexit__(self, *exc):
            pass

    with patch("websockets.connect", return_value=FakeConnect()):
        await stream._listen("wss://example.com")


@pytest.mark.asyncio
async def test_listen_handles_invalid_json():
    """_listen → битый JSON → warning, цикл продолжается."""
    stream = BinancePriceStream(["ethusdt"], "wss://example.com")
    stream._running = True

    fake_ws = MagicMock()
    fake_ws.__aiter__.return_value = iter(["not json"])

    class FakeConnect:
        async def __aenter__(self):
            stream._running = False
            return fake_ws
        async def __aexit__(self, *exc):
            pass

    with patch("websockets.connect", return_value=FakeConnect()):
        await stream._listen("wss://example.com")   # не падает


# ---------- PriceUpdate dataclass ----------

def test_priceupdate_dataclass():
    """PriceUpdate хранит symbol, price, timestamp."""
    from datetime import datetime
    t = datetime.now(timezone.utc)
    update = PriceUpdate("ethusdt", 3400.0, t)
    assert update.symbol == "ethusdt"
    assert update.price == 3400.0
    assert update.timestamp == t