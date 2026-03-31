"""Tests for ML feature engineering and trend predictor strategy."""

import numpy as np
import pandas as pd

from src.strategies.ml.feature_eng import build_features, build_target, prepare_dataset
from src.strategies.ml.trend_predictor import MLTrendStrategy
from src.engine.backtester import Backtester
from src.core.enums import SignalType


def _make_ohlcv(n: int = 500, seed: int = 42) -> pd.DataFrame:
    """Create realistic-looking OHLCV data."""
    rng = np.random.default_rng(seed)
    # Trending data with noise
    trend = np.sin(np.linspace(0, 4 * np.pi, n)) * 50
    close = 1000 + trend + np.cumsum(rng.normal(0, 2, n))
    high = close + rng.uniform(1, 10, n)
    low = close - rng.uniform(1, 10, n)
    open_ = close + rng.normal(0, 3, n)
    volume = rng.uniform(100, 5000, n)

    return pd.DataFrame({
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": volume,
    }, index=pd.date_range("2021-01-01", periods=n, freq="h"))


def test_build_features_shape():
    df = _make_ohlcv(200)
    features = build_features(df)
    assert len(features) == len(df)
    # Should have many feature columns
    assert len(features.columns) >= 15


def test_build_features_columns():
    df = _make_ohlcv(200)
    features = build_features(df, lookback_periods=[1, 4, 12])
    expected_cols = [
        "return_1h", "return_4h", "return_12h",
        "volatility_1h", "volatility_4h", "volatility_12h",
        "volume_ratio_20", "hl_range", "close_position",
        "rsi_14", "macd_diff", "bb_width", "bb_position",
        "atr_14", "chop_14",
    ]
    for col in expected_cols:
        assert col in features.columns, f"Missing column: {col}"


def test_build_target():
    df = _make_ohlcv(100)
    target = build_target(df, horizon=12)
    assert len(target) == len(df)
    assert set(target.dropna().unique()).issubset({0.0, 1.0})
    # Last 12 values should be NaN (no future data available)
    assert target.iloc[-12:].isna().all()


def test_prepare_dataset():
    df = _make_ohlcv(300)
    X, y = prepare_dataset(df, horizon=12)
    assert len(X) == len(y)
    assert len(X) > 0
    # No NaN values
    assert not X.isna().any().any()
    assert not y.isna().any()


def test_ml_strategy_train():
    df = _make_ohlcv(500)
    strategy = MLTrendStrategy({
        "model_path": "/tmp/test_trend_model.pkl",
        "buy_threshold": 0.6,
        "sell_threshold": 0.4,
        "horizon": 6,
    })

    metrics = strategy.train(df)
    assert "cv_accuracy_mean" in metrics
    assert metrics["n_samples"] > 0
    assert metrics["n_features"] > 0
    assert strategy.model is not None


def test_ml_strategy_generate_signal():
    df = _make_ohlcv(500)
    strategy = MLTrendStrategy({
        "model_path": "/tmp/test_trend_model2.pkl",
        "horizon": 6,
    })
    strategy.train(df)

    df = strategy.compute_indicators(df)
    signal = strategy.generate_signal(df, -2)

    assert signal.signal_type in (SignalType.BUY, SignalType.SELL, SignalType.HOLD)
    assert signal.confidence > 0
    if signal.signal_type == SignalType.BUY:
        assert signal.stop_loss is not None
        assert signal.take_profit is not None


def test_ml_strategy_hold_without_model():
    strategy = MLTrendStrategy({
        "model_path": "/tmp/nonexistent_model.pkl",
    })
    df = _make_ohlcv(100)
    df = strategy.compute_indicators(df)
    signal = strategy.generate_signal(df, -2)
    assert signal.signal_type == SignalType.HOLD


def test_ml_strategy_backtest():
    df = _make_ohlcv(500)
    strategy = MLTrendStrategy({
        "model_path": "/tmp/test_trend_model_bt.pkl",
        "horizon": 6,
        "buy_threshold": 0.55,
        "sell_threshold": 0.45,
    })
    strategy.train(df)

    backtester = Backtester(strategy=strategy, initial_balance=1000)
    result = backtester.run(df)

    assert result.initial_balance == 1000
    assert result.final_balance > 0
    assert len(result.equity_curve) == len(df)
