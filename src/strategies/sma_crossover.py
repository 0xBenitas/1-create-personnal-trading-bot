"""SMA Crossover Strategy.

Migrated from live-ftx.py and trading-bot-backtest-binance.ipynb.

Buy when SMA_fast > SMA_slow (Golden Cross).
Sell when SMA_fast < SMA_slow (Death Cross).
"""

import pandas as pd

from src.core.enums import SignalType
from src.core.models import Signal
from src.data.indicators import add_sma
from src.strategies.base import BaseStrategy


class SMACrossoverStrategy(BaseStrategy):
    """Simple Moving Average crossover strategy.

    Default config: sma_fast=200, sma_slow=600
    """

    def __init__(self, config: dict):
        super().__init__(config)
        self.sma_fast = config.get("sma_fast", 200)
        self.sma_slow = config.get("sma_slow", 600)

    def compute_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        df = add_sma(df, self.sma_fast)
        df = add_sma(df, self.sma_slow)
        return df

    def generate_signal(self, df: pd.DataFrame, index: int) -> Signal:
        row = df.iloc[index]
        timestamp = df.index[index]
        price = row["close"]

        fast_col = f"SMA{self.sma_fast}"
        slow_col = f"SMA{self.sma_slow}"

        fast_val = row[fast_col]
        slow_val = row[slow_col]

        # Skip if indicators not yet available (warmup period)
        if pd.isna(fast_val) or pd.isna(slow_val):
            return Signal(signal_type=SignalType.HOLD, price=price, timestamp=timestamp)

        if fast_val > slow_val:
            return Signal(signal_type=SignalType.BUY, price=price, timestamp=timestamp)
        elif fast_val < slow_val:
            return Signal(signal_type=SignalType.SELL, price=price, timestamp=timestamp)
        else:
            return Signal(signal_type=SignalType.HOLD, price=price, timestamp=timestamp)

    @property
    def required_warmup_periods(self) -> int:
        return self.sma_slow
