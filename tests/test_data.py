from collections import deque
from unittest.mock import MagicMock, patch
import pytest


def test_kline_buffer_maxlen():
    from data import KlineBuffer
    buf = KlineBuffer()
    for i in range(600):
        buf.push({"open": i, "high": i, "low": i, "close": i, "volume": 1.0})
    assert len(buf) == 512


def test_kline_buffer_snapshot_is_list():
    from data import KlineBuffer
    buf = KlineBuffer()
    buf.push({"open": 1, "high": 1, "low": 1, "close": 1, "volume": 1.0})
    snap = buf.snapshot()
    assert isinstance(snap, list)
    assert snap[-1]["close"] == 1


def test_kline_buffer_prefill_parses_binance_response():
    from data import KlineBuffer
    fake_row = [
        1700000000000, "148.32", "149.00", "147.50", "148.80", "50000.0",
        1700000899999, "7412000", 1200, "25000", "3705000", "0"
    ]
    mock_resp = MagicMock()
    mock_resp.json.return_value = [fake_row] * 512
    mock_resp.raise_for_status = MagicMock()

    with patch("httpx.Client") as mock_client:
        mock_client.return_value.__enter__.return_value.get.return_value = mock_resp
        buf = KlineBuffer()
        buf.prefill()

    assert len(buf) == 512
    snap = buf.snapshot()
    assert snap[0]["open"] == pytest.approx(148.32)
    assert snap[0]["close"] == pytest.approx(148.80)
    assert snap[0]["volume"] == pytest.approx(50000.0)
