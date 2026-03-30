"""Portfolio tracking module.

Tracks wallet balances, open positions, and trade history.
"""

from dataclasses import dataclass, field
from datetime import datetime

import pandas as pd
from loguru import logger

from src.core.models import Trade


@dataclass
class Portfolio:
    """Tracks the state of the trading portfolio."""

    fiat_balance: float = 0.0
    coin_balance: float = 0.0
    fiat_symbol: str = "USDT"
    coin_symbol: str = "BTC"
    trade_history: list[Trade] = field(default_factory=list)

    @property
    def total_value(self) -> float:
        """Total portfolio value in fiat (requires current price)."""
        return self.fiat_balance

    def value_at_price(self, price: float) -> float:
        """Total portfolio value at a given price."""
        return self.fiat_balance + self.coin_balance * price

    def add_trade(self, trade: Trade) -> None:
        """Record a completed trade."""
        self.trade_history.append(trade)
        logger.info(f"Trade recorded: {trade.reason} at {trade.entry_price}")

    def to_dataframe(self) -> pd.DataFrame:
        """Convert trade history to a DataFrame."""
        if not self.trade_history:
            return pd.DataFrame()

        records = []
        for t in self.trade_history:
            records.append({
                "entry_time": t.entry_time,
                "exit_time": t.exit_time,
                "side": t.side.value,
                "entry_price": t.entry_price,
                "exit_price": t.exit_price,
                "quantity": t.quantity,
                "fee": t.fee,
                "exit_fee": t.exit_fee,
                "pnl": t.pnl,
                "reason": t.reason,
            })
        return pd.DataFrame(records)
