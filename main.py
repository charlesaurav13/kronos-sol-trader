from __future__ import annotations

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor

import config
import logger as log
from data import listen
from kronos_model import KronosModel
from order_manager import OrderManager

logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="kronos")


async def main() -> None:
    log.info(
        f"Kronos SOL Trader  |  balance=${config.STARTING_BALANCE:.0f}"
        f"  leverage={config.LEVERAGE}x  margin={config.MARGIN_PCT*100:.0f}%"
        f"  SL={config.SL_PCT*100:.0f}%  TP={config.TP_PCT*100:.0f}%"
        f"  fee={config.FEE_RATE*100:.3f}%/side"
    )

    log.info("Loading Kronos-mini (downloading ~50MB on first run)...")
    model = KronosModel()
    mgr = OrderManager()
    loop = asyncio.get_event_loop()

    async def on_close(klines: list[dict], price: float) -> None:
        try:
            direction, confidence = await loop.run_in_executor(
                _executor, model.predict, klines
            )
        except Exception as exc:
            log.warn(f"Kronos inference failed: {exc}")
            mgr.on_candle(price)
            return
        log.kronos_signal(direction, confidence)
        mgr.on_signal(direction, confidence, price)
        mgr.on_candle(price)

    async def on_tick(price: float) -> None:
        mgr.on_tick(price)

    await listen(on_close, on_tick)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Shutting down.")
