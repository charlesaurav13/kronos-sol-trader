from __future__ import annotations

import asyncio
import json
import logging
from collections import deque
from typing import Awaitable, Callable

import httpx
import websockets

import config
import logger as log

_logger = logging.getLogger(__name__)

OnCandleClose = Callable[[list[dict], float], Awaitable[None]]
OnTick = Callable[[float], Awaitable[None]]


class KlineBuffer:
    def __init__(self) -> None:
        self._buf: deque[dict] = deque(maxlen=config.KLINE_LIMIT)

    def prefill(self) -> None:
        log.info(f"Pre-filling {config.KLINE_LIMIT} × {config.INTERVAL} candles...")
        with httpx.Client(timeout=30) as client:
            resp = client.get(
                config.REST_KLINES_URL,
                params={"symbol": config.SYMBOL, "interval": config.INTERVAL, "limit": config.KLINE_LIMIT},
            )
            resp.raise_for_status()
            for row in resp.json():
                self._buf.append({
                    "open":   float(row[1]),
                    "high":   float(row[2]),
                    "low":    float(row[3]),
                    "close":  float(row[4]),
                    "volume": float(row[5]),
                })
        log.info(f"Buffer ready: {len(self._buf)} candles")

    def push(self, candle: dict) -> None:
        self._buf.append(candle)

    def snapshot(self) -> list[dict]:
        return list(self._buf)

    def __len__(self) -> int:
        return len(self._buf)


async def listen(on_close: OnCandleClose, on_tick: OnTick) -> None:
    buf = KlineBuffer()
    buf.prefill()

    backoff = 1
    while True:
        try:
            async with websockets.connect(config.WS_URL, ping_interval=20) as ws:
                log.info("WebSocket connected")
                backoff = 1
                async for raw in ws:
                    msg = json.loads(raw)
                    stream = msg.get("stream", "")
                    data = msg.get("data", {})

                    if "kline" in stream:
                        k = data.get("k", {})
                        price = float(k.get("c", 0))
                        if k.get("x"):  # candle closed
                            buf.push({
                                "open":   float(k["o"]),
                                "high":   float(k["h"]),
                                "low":    float(k["l"]),
                                "close":  float(k["c"]),
                                "volume": float(k["v"]),
                            })
                            log.candle(price)
                            await on_close(buf.snapshot(), price)

                    elif "aggTrade" in stream:
                        price = float(data.get("p", 0))
                        await on_tick(price)

        except (websockets.exceptions.ConnectionClosed, OSError) as exc:
            log.warn(f"WebSocket disconnected: {exc}. Reconnecting in {backoff}s...")
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 30)
