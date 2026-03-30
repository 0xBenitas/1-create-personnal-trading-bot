import math

import numpy as np
import pandas as pd


def truncate(n: float, decimals: int = 0) -> str:
    """Truncate (floor) a number to N decimal places.

    Migrated from live-ftx.py.
    """
    r = math.floor(float(n) * 10**decimals) / 10**decimals
    return str(r)


def get_chop(high: pd.Series, low: pd.Series, close: pd.Series, window: int) -> pd.Series:
    """Calculate the Choppiness Index.

    Measures whether the market is trending or trading sideways.
    Values closer to 100 indicate choppiness (range-bound),
    values closer to 0 indicate a strong trend.

    Migrated from Complete_backtest.ipynb.
    """
    tr1 = pd.DataFrame(high - low).rename(columns={0: "tr1"})
    tr2 = pd.DataFrame(abs(high - close.shift(1))).rename(columns={0: "tr2"})
    tr3 = pd.DataFrame(abs(low - close.shift(1))).rename(columns={0: "tr3"})
    frames = [tr1, tr2, tr3]
    tr = pd.concat(frames, axis=1, join="inner").dropna().max(axis=1)
    atr = tr.rolling(1).mean()
    highh = high.rolling(window).max()
    lowl = low.rolling(window).min()
    ci = 100 * np.log10((atr.rolling(window).sum()) / (highh - lowl)) / np.log10(window)
    return ci
