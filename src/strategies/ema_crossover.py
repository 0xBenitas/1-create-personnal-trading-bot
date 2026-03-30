"""EMA Crossover Strategy with Stop Loss and Take Profit.

Migrated from Complete_backtest.ipynb.

Buy when EMA_fast > EMA_slow.
Sell when EMA_slow > EMA_fast, or SL/TP hit.
"""

import pandas as pd

from src.core.enums import SignalType
from src.core.models import Signal
from src.data.indicators import add_ema
from src.strategies.base import BaseStrategy


class EMACrossoverStrategy(BaseStrategy):
    """Exponential Moving Average crossover with stop loss and take profit.

    Default config: ema_fast=13, ema_slow=38, stop_loss_pct=0.02, take_profit_pct=0.10
    """

    def __init__(self, config: dict):
        super().__init__(config)
        self.ema_fast = config.get("ema_fast", 13)
        self.ema_slow = config.get("ema_slow", 38)
        self.stop_loss_pct = config.get("stop_loss_pct", 0.02)
        self.take_profit_pct = config.get("take_profit_pct", 0.10)

    def compute_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        df = add_ema(df, self.ema_fast)
        df = add_ema(df, self.ema_slow)
        return df

    def generate_signal(self, df: pd.DataFrame, index: int) -> Signal:
        row = df.iloc[index]
        timestamp = df.index[index]
        price = row["close"]

        fast_col = f"EMA{self.ema_fast}"
        slow_col = f"EMA{self.ema_slow}"

        fast_val = row[fast_col]
        slow_val = row[slow_col]

        if pd.isna(fast_val) or pd.isna(slow_val):
            return Signal(signal_type=SignalType.HOLD, price=price, timestamp=timestamp)

        if fast_val > slow_val:
            stop_loss = price - self.stop_loss_pct * price
            take_profit = price + self.take_profit_pct * price
            return Signal(
                signal_type=SignalType.BUY,
                price=price,
                timestamp=timestamp,
                stop_loss=stop_loss,
                take_profit=take_profit,
            )
        elif slow_val > fast_val:
            return Signal(signal_type=SignalType.SELL, price=price, timestamp=timestamp)
        else:
            return Signal(signal_type=SignalType.HOLD, price=price, timestamp=timestamp)

    @property
    def required_warmup_periods(self) -> int:
        return self.ema_slow
