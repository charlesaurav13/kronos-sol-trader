from unittest.mock import MagicMock, patch
import numpy as np
import pandas as pd
import pytest


def _make_pred_df(closes: list[float]) -> pd.DataFrame:
    return pd.DataFrame({
        "open": closes,
        "high": closes,
        "low": closes,
        "close": closes,
        "volume": [0.0] * len(closes),
        "amount": [0.0] * len(closes),
    })


def _make_klines(n: int = 20, price: float = 150.0) -> list[dict]:
    return [{"open": price, "high": price, "low": price, "close": price, "volume": 1000.0}] * n


@patch("kronos_model.KronosPredictor")
@patch("kronos_model.KronosTokenizer")
@patch("kronos_model.Kronos")
def test_direction_up_when_predicted_close_above_current(mock_kronos, mock_tok, mock_pred):
    from kronos_model import KronosModel
    model = KronosModel.__new__(KronosModel)
    closes = [150.0 + i * 0.5 for i in range(60)]  # trending up
    direction, confidence = model._derive(150.0, _make_pred_df(closes))
    assert direction == "up"
    assert 0.0 <= confidence <= 1.0


@patch("kronos_model.KronosPredictor")
@patch("kronos_model.KronosTokenizer")
@patch("kronos_model.Kronos")
def test_direction_down_when_predicted_close_below_current(mock_kronos, mock_tok, mock_pred):
    from kronos_model import KronosModel
    model = KronosModel.__new__(KronosModel)
    closes = [150.0 - i * 0.5 for i in range(60)]  # trending down
    direction, confidence = model._derive(150.0, _make_pred_df(closes))
    assert direction == "down"
    assert 0.0 <= confidence <= 1.0


def test_confidence_is_high_for_consistent_trend():
    from kronos_model import KronosModel
    model = KronosModel.__new__(KronosModel)
    closes = [150.0 + i for i in range(60)]
    direction, confidence = model._derive(150.0, _make_pred_df(closes))
    assert direction == "up"
    assert confidence > 0.7


def test_confidence_is_low_for_noisy_prediction():
    from kronos_model import KronosModel
    model = KronosModel.__new__(KronosModel)
    closes = [150.0 + (1 if i % 2 == 0 else -0.9) * 0.1 for i in range(60)]
    _, confidence = model._derive(150.0, _make_pred_df(closes))
    assert confidence < 0.6


def test_confidence_clamped_between_0_and_1():
    from kronos_model import KronosModel
    model = KronosModel.__new__(KronosModel)
    closes = [150.0 + i * 10 for i in range(60)]  # extreme move
    _, confidence = model._derive(150.0, _make_pred_df(closes))
    assert 0.0 <= confidence <= 1.0


def test_derive_handles_single_candle_prediction():
    from kronos_model import KronosModel
    model = KronosModel.__new__(KronosModel)
    closes = [155.0]  # single row
    pred_df = pd.DataFrame({
        "open": closes, "high": closes, "low": closes,
        "close": closes, "volume": [0.0], "amount": [0.0],
    })
    direction, confidence = model._derive(150.0, pred_df)
    assert direction == "up"
    assert isinstance(confidence, float)
    assert not pd.isna(confidence)
    assert 0.0 <= confidence <= 1.0
