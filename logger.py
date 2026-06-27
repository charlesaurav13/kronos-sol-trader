from datetime import datetime, timezone

_RESET  = "\033[0m"
_CYAN   = "\033[96m"
_GREEN  = "\033[92m"
_RED    = "\033[91m"
_YELLOW = "\033[93m"
_BLUE   = "\033[94m"
_BOLD   = "\033[1m"
_DIM    = "\033[2m"


def _ts() -> str:
    return datetime.now(tz=timezone.utc).strftime("%H:%M:%S")


def candle(price: float) -> None:
    print(f"{_DIM}[{_ts()}]{_RESET} {_CYAN}● CANDLE{_RESET}   SOL/USDT  ${price:,.2f}")


def kronos_signal(direction: str, confidence: float) -> None:
    arrow = "▲" if direction == "up" else "▼"
    color = _GREEN if direction == "up" else _RED
    print(f"{_DIM}[{_ts()}]{_RESET} {_BLUE}◆ KRONOS{_RESET}   {color}{arrow} {direction.upper()}{_RESET}  conf={confidence:.2f}")


def open_position(side: str, qty: float, entry: float, sl: float, tp: float, margin: float, fee: float) -> None:
    color = _GREEN if side == "LONG" else _RED
    arrow = "▲" if side == "LONG" else "▼"
    print(
        f"{_DIM}[{_ts()}]{_RESET} {color}{arrow} {side}{_RESET}"
        f"      qty={qty:.4f} SOL  entry=${entry:,.2f}"
        f"  SL=${sl:,.2f}  TP=${tp:,.2f}  margin=${margin:.2f}  fee=${fee:.2f}"
    )


def close_position(reason: str, exit_price: float, net_pnl: float, pnl_pct: float, balance: float) -> None:
    color = _GREEN if net_pnl >= 0 else _RED
    sign = "+" if net_pnl >= 0 else ""
    print(
        f"{_DIM}[{_ts()}]{_RESET} {color}✓ {reason}{_RESET}"
        f"  exit=${exit_price:,.2f}"
        f"  pnl={color}{sign}${net_pnl:.2f} ({sign}{pnl_pct:.1f}% on margin){_RESET}"
        f"  balance=${balance:,.2f}"
    )


def hold(side: str, unrealized: float, balance: float) -> None:
    color = _GREEN if unrealized >= 0 else _RED
    sign = "+" if unrealized >= 0 else ""
    print(
        f"{_DIM}[{_ts()}]{_RESET} {_DIM}  HOLD     {side}"
        f"  unrealized={color}{sign}${unrealized:.2f}{_RESET}"
        f"  cash=${balance:,.2f}"
    )


def warn(msg: str) -> None:
    print(f"{_DIM}[{_ts()}]{_RESET} {_YELLOW}⚠ WARN{_RESET}    {msg}")


def info(msg: str) -> None:
    print(f"{_DIM}[{_ts()}]{_RESET} {_DIM}ℹ  {msg}{_RESET}")
