from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

import numpy as np
import pandas as pd

import config
from kronos_vendor import Kronos, KronosPredictor, KronosTokenizer

logger = logging.getLogger(__name__)

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="kronos")


class KronosModel:
    def __init__(self) -> None:
        self._predictor: KronosPredictor | None = None
        self._load()

    def _load(self) -> None:
        logger.info("Loading %s from HuggingFace...", config.KRONOS_MODEL)
        tokenizer = KronosTokenizer.from_pretrained(config.KRONOS_TOKENIZER)
        model = Kronos.from_pretrained(config.KRONOS_MODEL)
        self._predictor = KronosPredictor(model, tokenizer, max_context=config.KLINE_LIMIT)
        logger.info("Kronos-mini loaded")

    def predict(self, klines: list[dict], interval_minutes: int = 15) -> tuple[Literal["up", "down"], float]:
        n = len(klines)
        now = pd.Timestamp.now(tz="UTC").floor(f"{interval_minutes}min")
        x_ts = pd.date_range(end=now, periods=n, freq=f"{interval_minutes}min", tz="UTC")
        y_ts = pd.date_range(
            start=x_ts[-1] + pd.Timedelta(minutes=interval_minutes),
            periods=config.PRED_LEN,
            freq=f"{interval_minutes}min",
            tz="UTC",
        )
        df = pd.DataFrame(klines)[["open", "high", "low", "close", "volume"]]
        df["amount"] = df["volume"] * df[["open", "high", "low", "close"]].mean(axis=1)

        pred_df = self._predictor.predict(
            df=df,
            x_timestamp=pd.Series(x_ts),
            y_timestamp=pd.Series(y_ts),
            pred_len=config.PRED_LEN,
            T=1.0,
            top_p=0.9,
            sample_count=1,
            verbose=False,
        )
        return self._derive(float(klines[-1]["close"]), pred_df)

    def _derive(self, current: float, pred_df: pd.DataFrame) -> tuple[Literal["up", "down"], float]:
        closes = pred_df["close"].values.astype(float)
        direction: Literal["up", "down"] = "up" if closes[-1] > current else "down"
        if len(closes) < 2:
            magnitude = min(abs(closes[-1] - current) / (abs(current) + 1e-9) * 20.0, 1.0)
            return direction, round(0.4 * magnitude, 4)
        changes = np.diff(closes)
        consistency = float(np.mean(changes > 0)) if direction == "up" else float(np.mean(changes < 0))
        magnitude = min(abs(closes[-1] - current) / (abs(current) + 1e-9) * 20.0, 1.0)
        confidence = round(0.6 * consistency + 0.4 * magnitude, 4)
        return direction, confidence
