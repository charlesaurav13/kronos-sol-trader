from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

import config
import logger

Side = Literal["LONG", "SHORT"]
ExitReason = Literal["TP", "SL", "SIGNAL_FLIP"]


@dataclass
class Position:
    side: Side
    entry_price: float
    sol_qty: float
    margin: float
    position_value: float
    sl_price: float
    tp_price: float
    entry_fee: float
    entry_time: datetime
    kronos_confidence: float


class OrderManager:
    def __init__(self) -> None:
        self.balance: float = config.STARTING_BALANCE
        self.position: Position | None = None
        self._init_csvs()

    def _init_csvs(self) -> None:
        if not config.TRADES_CSV.exists():
            with open(config.TRADES_CSV, "w", newline="") as f:
                csv.writer(f).writerow([
                    "timestamp", "side", "entry_price", "exit_price",
                    "sol_qty", "margin_usd", "position_value_usd",
                    "entry_fee_usd", "exit_fee_usd", "raw_pnl_usd",
                    "net_pnl_usd", "net_pnl_pct_margin", "exit_reason",
                    "balance_after", "duration_mins", "kronos_confidence",
                ])
        if not config.PORTFOLIO_CSV.exists():
            with open(config.PORTFOLIO_CSV, "w", newline="") as f:
                csv.writer(f).writerow([
                    "timestamp", "balance", "sol_price", "position_side",
                    "position_value", "unrealized_pnl", "equity",
                ])

    def on_signal(self, direction: str, confidence: float, price: float) -> None:
        if self.balance < config.MIN_BALANCE:
            logger.warn(f"Balance ${self.balance:.2f} below minimum, skipping signal")
            return
        target: Side = "LONG" if direction == "up" else "SHORT"
        if self.position is None:
            self._open(target, price, confidence)
        elif self.position.side != target:
            self._close(price, "SIGNAL_FLIP")
            self._open(target, price, confidence)

    def on_tick(self, price: float) -> None:
        if self.position is None:
            return
        p = self.position
        if p.side == "LONG":
            if price <= p.sl_price:
                self._close(price, "SL")
            elif price >= p.tp_price:
                self._close(price, "TP")
        else:
            if price >= p.sl_price:
                self._close(price, "SL")
            elif price <= p.tp_price:
                self._close(price, "TP")

    def on_candle(self, price: float) -> None:
        unrealized = self._unrealized(price)
        pos_val = self.position.position_value if self.position else 0.0
        margin = self.position.margin if self.position else 0.0
        equity = self.balance + margin + unrealized
        side_str = self.position.side if self.position else "NONE"
        now = datetime.now(tz=timezone.utc).isoformat()
        with open(config.PORTFOLIO_CSV, "a", newline="") as f:
            csv.writer(f).writerow([now, self.balance, price, side_str, pos_val, unrealized, equity])
        if self.position:
            logger.hold(self.position.side, unrealized, self.balance)

    def _open(self, side: Side, price: float, confidence: float) -> None:
        margin = self.balance * config.MARGIN_PCT
        position_value = margin * config.LEVERAGE
        sol_qty = position_value / price
        entry_fee = position_value * config.FEE_RATE
        sl_price = price * (1 - config.SL_PCT) if side == "LONG" else price * (1 + config.SL_PCT)
        tp_price = price * (1 + config.TP_PCT) if side == "LONG" else price * (1 - config.TP_PCT)
        self.balance -= margin
        self.position = Position(
            side=side,
            entry_price=price,
            sol_qty=sol_qty,
            margin=margin,
            position_value=position_value,
            sl_price=sl_price,
            tp_price=tp_price,
            entry_fee=entry_fee,
            entry_time=datetime.now(tz=timezone.utc),
            kronos_confidence=confidence,
        )
        logger.open_position(side, sol_qty, price, sl_price, tp_price, margin, entry_fee)

    def _close(self, price: float, reason: ExitReason) -> None:
        p = self.position
        if p is None:
            return
        exit_fee = p.position_value * config.FEE_RATE
        raw_pnl = ((price - p.entry_price) if p.side == "LONG" else (p.entry_price - price)) * p.sol_qty
        net_pnl = raw_pnl - p.entry_fee - exit_fee
        net_pnl_pct = (net_pnl / p.margin) * 100
        self.balance += p.margin + net_pnl
        now = datetime.now(tz=timezone.utc)
        duration = int((now - p.entry_time).total_seconds() / 60)
        with open(config.TRADES_CSV, "a", newline="") as f:
            csv.writer(f).writerow([
                now.isoformat(), p.side, p.entry_price, price,
                p.sol_qty, p.margin, p.position_value,
                p.entry_fee, exit_fee, raw_pnl,
                net_pnl, net_pnl_pct, reason,
                self.balance, duration, p.kronos_confidence,
            ])
        logger.close_position(reason, price, net_pnl, net_pnl_pct, self.balance)
        self.position = None

    def _unrealized(self, price: float) -> float:
        if self.position is None:
            return 0.0
        p = self.position
        raw = ((price - p.entry_price) if p.side == "LONG" else (p.entry_price - price)) * p.sol_qty
        return raw - p.entry_fee
