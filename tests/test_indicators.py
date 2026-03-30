"""Tests for technical indicators."""

import numpy as np
import pandas as pd

from src.data.indicators import add_sma, add_ema, add_rsi, add_bollinger_bands


def _make_ohlcv(n: int = 100, seed: int = 42) -> pd.DataFrame:
    """Create a simple OHLCV DataFrame for testing."""
    rng = np.random.default_rng(seed)
    close = 100 + np.cumsum(rng.normal(0, 1, n))
    return pd.DataFrame({
        "open": close - rng.uniform(0, 1, n),
        "high": close + rng.uniform(0, 2, n),
        "low": close - rng.uniform(0, 2, n),
        "close": close,
        "volume": rng.uniform(100, 1000, n),
    }, index=pd.date_range("2021-01-01", periods=n, freq="h"))


def test_add_sma():
    df = _make_ohlcv(200)
    df = add_sma(df, 20)
    assert "SMA20" in df.columns
    # First 19 values should be NaN
    assert df["SMA20"].iloc[:19].isna().all()
    # 20th value should be the mean of first 20 close prices
    expected = df["close"].iloc[:20].mean()
    assert abs(df["SMA20"].iloc[19] - expected) < 1e-6


def test_add_ema():
    df = _make_ohlcv(100)
    df = add_ema(df, 13)
    assert "EMA13" in df.columns
    # EMA should have values after warmup
    assert not df["EMA13"].iloc[-1:].isna().any()


def test_add_rsi():
    df = _make_ohlcv(100)
    df = add_rsi(df, 14)
    assert "RSI" in df.columns
    # RSI should be between 0 and 100
    valid_rsi = df["RSI"].dropna()
    assert (valid_rsi >= 0).all()
    assert (valid_rsi <= 100).all()


def test_add_bollinger_bands():
    df = _make_ohlcv(100)
    df = add_bollinger_bands(df, 20)
    assert "BOL_H_BAND" in df.columns
    assert "BOL_L_BAND" in df.columns
    assert "BOL_MAVG_BAND" in df.columns
    # Upper band should be above lower band
    valid = df.dropna(subset=["BOL_H_BAND", "BOL_L_BAND"])
    assert (valid["BOL_H_BAND"] >= valid["BOL_L_BAND"]).all()
