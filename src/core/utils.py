import math

import numpy as np
import pandas as pd


def truncate(n: float, decimals: int = 0) -> str:
    """Floor a number to N decimal places. Used for order sizing."""
    r = math.floor(float(n) * 10**decimals) / 10**decimals
    return str(r)


def get_chop(high: pd.Series, low: pd.Series, close: pd.Series, window: int) -> pd.Series:
    """Choppiness Index — measures if market is trending or ranging.

    > 50 = choppy/ranging (GOOD for grid bot)
    < 50 = trending (BAD for grid bot, risk of breakout)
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


def calculate_grid_levels(
    lower: float,
    upper: float,
    num_grids: int,
    spacing: str = "arithmetic",
) -> list[float]:
    """Calculate grid price levels.

    Args:
        lower: Lower price bound.
        upper: Upper price bound.
        num_grids: Number of grid lines.
        spacing: 'arithmetic' (equal $ spacing) or 'geometric' (equal % spacing).

    Returns:
        Sorted list of price levels from lower to upper.
    """
    if spacing == "geometric":
        log_lower = np.log(lower)
        log_upper = np.log(upper)
        levels = np.exp(np.linspace(log_lower, log_upper, num_grids + 1))
    else:
        levels = np.linspace(lower, upper, num_grids + 1)

    return sorted([round(p, 2) for p in levels])


def calculate_quantity_per_grid(
    total_investment: float,
    num_grids: int,
    reference_price: float,
    fee_rate: float = 0.001,
) -> float:
    """Calculate quantity to allocate per grid level.

    Splits total investment equally across grid levels, accounting for fees.
    """
    investment_per_grid = total_investment / num_grids
    quantity = investment_per_grid / reference_price
    # Reserve for fees
    quantity *= (1 - fee_rate)
    return quantity
