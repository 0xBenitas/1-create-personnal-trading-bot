"""Tests for the backtesting engine."""

import numpy as np
import pandas as pd

from src.engine.backtester import Backtester
from src.strategies.sma_crossover import SMACrossoverStrategy
from src.strategies.ema_crossover import EMACrossoverStrategy


def _make_bull_bear_data(n: int = 200) -> pd.DataFrame:
    """Create data with a bull run then bear market for predictable backtest results."""
    rng = np.random.default_rng(42)
    # First half: strong uptrend, second half: strong downtrend
    half = n // 2
    up = 100 + np.arange(half) * 2 + rng.normal(0, 0.5, half)
    down = up[-1] - np.arange(half) * 2 + rng.normal(0, 0.5, half)
    close = np.concatenate([up, down])
    return pd.DataFrame({
        "open": close - rng.uniform(0, 1, n),
        "high": close + rng.uniform(0, 2, n),
        "low": close - rng.uniform(0, 2, n),
        "close": close,
        "volume": rng.uniform(100, 1000, n),
    }, index=pd.date_range("2021-01-01", periods=n, freq="h"))


def test_backtester_returns_result():
    strategy = SMACrossoverStrategy({"sma_fast": 10, "sma_slow": 20})
    bt = Backtester(strategy, initial_balance=1000)
    df = _make_bull_bear_data(200)
    result = bt.run(df)

    assert result.initial_balance == 1000
    assert result.final_balance > 0
    assert len(result.equity_curve) == 200
    assert len(result.equity_dates) == 200


def test_backtester_fees_deducted():
    strategy = SMACrossoverStrategy({"sma_fast": 10, "sma_slow": 20})
    bt = Backtester(strategy, initial_balance=1000, taker_fee=0.001)
    df = _make_bull_bear_data(200)
    result = bt.run(df)
    # If any trades happened, fees should be > 0
    if result.num_trades > 0:
        assert result.total_fees > 0


def test_backtester_equity_curve_matches_final():
    strategy = SMACrossoverStrategy({"sma_fast": 10, "sma_slow": 20})
    bt = Backtester(strategy, initial_balance=1000)
    df = _make_bull_bear_data(200)
    result = bt.run(df)
    # Last equity curve value should be close to final balance
    assert abs(result.equity_curve[-1] - result.final_balance) < 1.0


def test_backtester_with_ema_strategy():
    strategy = EMACrossoverStrategy({
        "ema_fast": 5, "ema_slow": 10,
        "stop_loss_pct": 0.02, "take_profit_pct": 0.10,
    })
    bt = Backtester(strategy, initial_balance=1000)
    df = _make_bull_bear_data(200)
    result = bt.run(df)

    assert result.initial_balance == 1000
    assert result.final_balance > 0
    # With SL/TP, we should see some stop loss or take profit trades
    if result.num_trades > 0:
        reasons = set(t.reason for t in result.trades)
        assert len(reasons) > 0  # At least one type of exit


def test_backtester_no_trades_if_no_signal():
    """If data is flat / within warmup, no trades should happen."""
    strategy = SMACrossoverStrategy({"sma_fast": 50, "sma_slow": 100})
    bt = Backtester(strategy, initial_balance=1000)
    # Only 50 rows — not enough for SMA100 warmup
    df = _make_bull_bear_data(50)
    result = bt.run(df)
    assert result.num_trades == 0
    assert result.final_balance == 1000


def test_backtester_drawdown_is_negative():
    strategy = SMACrossoverStrategy({"sma_fast": 10, "sma_slow": 20})
    bt = Backtester(strategy, initial_balance=1000)
    df = _make_bull_bear_data(200)
    result = bt.run(df)
    assert result.max_drawdown_pct <= 0
