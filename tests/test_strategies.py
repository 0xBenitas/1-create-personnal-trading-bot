"""Tests for trading strategies."""

import numpy as np
import pandas as pd

from src.core.enums import SignalType
from src.strategies.sma_crossover import SMACrossoverStrategy
from src.strategies.ema_crossover import EMACrossoverStrategy
from src.strategies import get_strategy


def _make_trending_data(n: int = 700, trend: str = "up") -> pd.DataFrame:
    """Create OHLCV data with a clear trend for strategy testing."""
    rng = np.random.default_rng(42)
    if trend == "up":
        close = 100 + np.arange(n) * 0.5 + rng.normal(0, 0.5, n)
    else:
        close = 500 - np.arange(n) * 0.5 + rng.normal(0, 0.5, n)
    return pd.DataFrame({
        "open": close - rng.uniform(0, 1, n),
        "high": close + rng.uniform(0, 2, n),
        "low": close - rng.uniform(0, 2, n),
        "close": close,
        "volume": rng.uniform(100, 1000, n),
    }, index=pd.date_range("2021-01-01", periods=n, freq="h"))


def test_sma_crossover_indicators():
    strategy = SMACrossoverStrategy({"sma_fast": 10, "sma_slow": 20})
    df = _make_trending_data(100)
    df = strategy.compute_indicators(df)
    assert "SMA10" in df.columns
    assert "SMA20" in df.columns


def test_sma_crossover_signal_during_warmup():
    strategy = SMACrossoverStrategy({"sma_fast": 10, "sma_slow": 20})
    df = _make_trending_data(100)
    df = strategy.compute_indicators(df)
    signal = strategy.generate_signal(df, 5)  # During warmup
    assert signal.signal_type == SignalType.HOLD


def test_sma_crossover_buy_signal_uptrend():
    strategy = SMACrossoverStrategy({"sma_fast": 10, "sma_slow": 20})
    df = _make_trending_data(100, trend="up")
    df = strategy.compute_indicators(df)
    # In an uptrend, fast SMA should be above slow SMA after warmup
    signal = strategy.generate_signal(df, 90)
    assert signal.signal_type == SignalType.BUY


def test_sma_crossover_sell_signal_downtrend():
    strategy = SMACrossoverStrategy({"sma_fast": 10, "sma_slow": 20})
    df = _make_trending_data(100, trend="down")
    df = strategy.compute_indicators(df)
    signal = strategy.generate_signal(df, 90)
    assert signal.signal_type == SignalType.SELL


def test_ema_crossover_has_sl_tp():
    strategy = EMACrossoverStrategy({
        "ema_fast": 5, "ema_slow": 10,
        "stop_loss_pct": 0.02, "take_profit_pct": 0.10,
    })
    df = _make_trending_data(50, trend="up")
    df = strategy.compute_indicators(df)
    signal = strategy.generate_signal(df, 40)
    if signal.signal_type == SignalType.BUY:
        assert signal.stop_loss is not None
        assert signal.take_profit is not None
        assert signal.stop_loss < signal.price
        assert signal.take_profit > signal.price


def test_ema_crossover_warmup():
    strategy = EMACrossoverStrategy({"ema_fast": 13, "ema_slow": 38})
    assert strategy.required_warmup_periods == 38


def test_get_strategy_registry():
    strategy = get_strategy("sma_crossover", {"sma_fast": 200, "sma_slow": 600})
    assert isinstance(strategy, SMACrossoverStrategy)
    assert strategy.sma_fast == 200


def test_get_strategy_unknown():
    try:
        get_strategy("unknown_strategy", {})
        assert False, "Should have raised ValueError"
    except ValueError:
        pass
