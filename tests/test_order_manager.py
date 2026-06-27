import csv
from datetime import datetime, timezone
from pathlib import Path
import pytest
import config

# Override CSV paths to temp files for tests
config.TRADES_CSV = Path("/tmp/test_trades.csv")
config.PORTFOLIO_CSV = Path("/tmp/test_portfolio.csv")
config.STARTING_BALANCE = 1000.0

from order_manager import OrderManager, Position


@pytest.fixture(autouse=True)
def clean_csvs():
    config.TRADES_CSV.unlink(missing_ok=True)
    config.PORTFOLIO_CSV.unlink(missing_ok=True)
    yield
    config.TRADES_CSV.unlink(missing_ok=True)
    config.PORTFOLIO_CSV.unlink(missing_ok=True)


@pytest.fixture
def mgr():
    return OrderManager()


def test_initial_state(mgr):
    assert mgr.balance == 1000.0
    assert mgr.position is None


def test_open_long_calculates_correctly(mgr):
    mgr.on_signal("up", 0.75, 150.0)
    p = mgr.position
    assert p is not None
    assert p.side == "LONG"
    assert p.margin == pytest.approx(250.0)
    assert p.position_value == pytest.approx(2500.0)
    assert p.sol_qty == pytest.approx(2500.0 / 150.0)
    assert p.sl_price == pytest.approx(150.0 * 0.97)
    assert p.tp_price == pytest.approx(150.0 * 1.06)
    assert p.entry_fee == pytest.approx(2500.0 * 0.0005)
    assert mgr.balance == pytest.approx(750.0)  # 1000 - 250 margin


def test_open_short_calculates_correctly(mgr):
    mgr.on_signal("down", 0.65, 150.0)
    p = mgr.position
    assert p is not None
    assert p.side == "SHORT"
    assert p.sl_price == pytest.approx(150.0 * 1.03)
    assert p.tp_price == pytest.approx(150.0 * 0.94)


def test_tp_closes_long(mgr):
    mgr.on_signal("up", 0.75, 150.0)
    tp_price = mgr.position.tp_price
    mgr.on_tick(tp_price)
    assert mgr.position is None
    sol_qty = 2500.0 / 150.0
    raw_pnl = (tp_price - 150.0) * sol_qty
    fees = 2500.0 * 0.0005 * 2
    expected_balance = 750.0 + 250.0 + raw_pnl - fees
    assert mgr.balance == pytest.approx(expected_balance, rel=1e-4)


def test_sl_closes_long(mgr):
    mgr.on_signal("up", 0.75, 150.0)
    sl_price = mgr.position.sl_price
    mgr.on_tick(sl_price)
    assert mgr.position is None
    sol_qty = 2500.0 / 150.0
    raw_pnl = (sl_price - 150.0) * sol_qty  # negative
    fees = 2500.0 * 0.0005 * 2
    expected_balance = 750.0 + 250.0 + raw_pnl - fees
    assert mgr.balance == pytest.approx(expected_balance, rel=1e-4)


def test_tp_closes_short(mgr):
    mgr.on_signal("down", 0.65, 150.0)
    tp_price = mgr.position.tp_price  # 150 * 0.94
    mgr.on_tick(tp_price)
    assert mgr.position is None
    sol_qty = 2500.0 / 150.0
    raw_pnl = (150.0 - tp_price) * sol_qty
    fees = 2500.0 * 0.0005 * 2
    expected_balance = 750.0 + 250.0 + raw_pnl - fees
    assert mgr.balance == pytest.approx(expected_balance, rel=1e-4)


def test_sl_closes_short(mgr):
    mgr.on_signal("down", 0.65, 150.0)
    sl_price = mgr.position.sl_price  # 150 * 1.03
    mgr.on_tick(sl_price)
    assert mgr.position is None
    sol_qty = 2500.0 / 150.0
    raw_pnl = (150.0 - sl_price) * sol_qty  # negative
    fees = 2500.0 * 0.0005 * 2
    expected_balance = 750.0 + 250.0 + raw_pnl - fees
    assert mgr.balance == pytest.approx(expected_balance, rel=1e-4)


def test_same_direction_signal_is_noop(mgr):
    mgr.on_signal("up", 0.75, 150.0)
    first_position = mgr.position
    mgr.on_signal("up", 0.80, 151.0)
    assert mgr.position is first_position  # same object, no change


def test_signal_flip_closes_and_reopens(mgr):
    mgr.on_signal("up", 0.75, 150.0)
    assert mgr.position.side == "LONG"
    mgr.on_signal("down", 0.68, 152.0)
    assert mgr.position is not None
    assert mgr.position.side == "SHORT"
    assert mgr.position.entry_price == 152.0


def test_balance_too_low_skips_signal(mgr):
    mgr.balance = 5.0
    mgr.on_signal("up", 0.75, 150.0)
    assert mgr.position is None
    assert mgr.balance == 5.0


def test_tick_no_position_is_noop(mgr):
    mgr.on_tick(9999.0)  # should not raise
    assert mgr.position is None


def test_trade_written_to_csv(mgr):
    mgr.on_signal("up", 0.75, 150.0)
    tp_price = mgr.position.tp_price
    mgr.on_tick(tp_price)
    rows = list(csv.reader(open(config.TRADES_CSV)))
    assert len(rows) == 2  # header + 1 trade
    assert rows[1][1] == "LONG"
    assert rows[1][12] == "TP"


def test_portfolio_written_on_candle(mgr):
    mgr.on_signal("up", 0.75, 150.0)
    mgr.on_candle(151.0)
    rows = list(csv.reader(open(config.PORTFOLIO_CSV)))
    assert len(rows) == 2  # header + 1 snapshot
    assert rows[1][3] == "LONG"
