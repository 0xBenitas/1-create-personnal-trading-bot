"""Feature engineering for ML trading strategies.

Builds feature vectors from OHLCV data and technical indicators
for use with sklearn classifiers.
"""

import numpy as np
import pandas as pd
import ta

from src.core.utils import get_chop


def build_features(df: pd.DataFrame, lookback_periods: list[int] | None = None) -> pd.DataFrame:
    """Build a feature DataFrame from OHLCV data.

    Creates price-based, technical, and lagged features suitable for
    trend classification models.

    Args:
        df: OHLCV DataFrame with columns: open, high, low, close, volume.
        lookback_periods: Periods for computing returns/volatility (default: [1, 4, 12, 24]).

    Returns:
        DataFrame with feature columns added. Rows with NaN are NOT dropped
        (caller should handle this).
    """
    if lookback_periods is None:
        lookback_periods = [1, 4, 12, 24]

    features = pd.DataFrame(index=df.index)

    # --- Price-based features ---
    for period in lookback_periods:
        # Returns over N periods
        features[f"return_{period}h"] = df["close"].pct_change(period)
        # Volatility (rolling std of returns)
        features[f"volatility_{period}h"] = df["close"].pct_change().rolling(max(period, 2)).std()

    # Volume ratio (current vs rolling mean)
    features["volume_ratio_20"] = df["volume"] / df["volume"].rolling(20).mean()

    # High-low range normalized by close
    features["hl_range"] = (df["high"] - df["low"]) / df["close"]

    # Close position within high-low range
    features["close_position"] = (df["close"] - df["low"]) / (df["high"] - df["low"] + 1e-10)

    # --- Technical indicators ---
    # RSI
    features["rsi_14"] = ta.momentum.rsi(close=df["close"], window=14)

    # MACD
    macd = ta.trend.MACD(close=df["close"], window_fast=12, window_slow=26, window_sign=9)
    features["macd_diff"] = macd.macd_diff()

    # Bollinger Band width
    bb = ta.volatility.BollingerBands(close=df["close"], window=20, window_dev=2)
    features["bb_width"] = (bb.bollinger_hband() - bb.bollinger_lband()) / bb.bollinger_mavg()
    features["bb_position"] = (df["close"] - bb.bollinger_lband()) / (
        bb.bollinger_hband() - bb.bollinger_lband() + 1e-10
    )

    # ATR normalized
    features["atr_14"] = ta.volatility.average_true_range(
        high=df["high"], low=df["low"], close=df["close"], window=14
    ) / df["close"]

    # Choppiness index
    features["chop_14"] = get_chop(high=df["high"], low=df["low"], close=df["close"], window=14)

    # --- SMA/EMA slopes ---
    sma_20 = ta.trend.sma_indicator(df["close"], window=20)
    sma_50 = ta.trend.sma_indicator(df["close"], window=50)
    ema_13 = ta.trend.ema_indicator(close=df["close"], window=13)
    ema_38 = ta.trend.ema_indicator(close=df["close"], window=38)

    features["sma_20_slope"] = sma_20.pct_change(5)
    features["sma_50_slope"] = sma_50.pct_change(5)
    features["ema_crossover_dist"] = (ema_13 - ema_38) / df["close"]
    features["sma_crossover_dist"] = (sma_20 - sma_50) / df["close"]

    # Price distance from SMAs
    features["dist_sma_20"] = (df["close"] - sma_20) / sma_20
    features["dist_sma_50"] = (df["close"] - sma_50) / sma_50

    # Stochastic RSI
    features["stoch_rsi_k"] = ta.momentum.stochrsi_k(close=df["close"], window=14, smooth1=3, smooth2=3)

    return features


def build_target(
    df: pd.DataFrame,
    horizon: int = 12,
    threshold: float = 0.0,
) -> pd.Series:
    """Build binary classification target: will price go up over the next N periods?

    Args:
        df: OHLCV DataFrame.
        horizon: Number of periods to look ahead.
        threshold: Minimum return to count as "up" (0.0 = any positive return).

    Returns:
        Binary Series: 1 if future return > threshold, 0 otherwise.
    """
    future_return = df["close"].shift(-horizon) / df["close"] - 1
    target = pd.Series(np.nan, index=df.index, name="target")
    valid = future_return.notna()
    target[valid] = (future_return[valid] > threshold).astype(int)
    return target


def prepare_dataset(
    df: pd.DataFrame,
    horizon: int = 12,
    threshold: float = 0.0,
    lookback_periods: list[int] | None = None,
) -> tuple[pd.DataFrame, pd.Series]:
    """Build features and target, dropping rows with NaN.

    Returns:
        Tuple of (features DataFrame, target Series) with aligned indices.
    """
    features = build_features(df, lookback_periods)
    target = build_target(df, horizon, threshold)

    # Combine and drop NaN rows
    combined = pd.concat([features, target], axis=1).dropna()

    X = combined.drop(columns=["target"])
    y = combined["target"]

    return X, y
