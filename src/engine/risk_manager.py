"""Risk management module.

Handles position sizing, stop loss/take profit, and max drawdown enforcement.
"""

from dataclasses import dataclass
from loguru import logger


@dataclass
class RiskParams:
    stop_loss_pct: float = 0.02
    take_profit_pct: float = 0.10
    max_drawdown_pct: float = 0.20
    min_trade_size_usd: float = 5.0
    position_size: float = 1.0  # fraction of available balance


class RiskManager:
    """Validates trades against risk parameters."""

    def __init__(self, params: RiskParams):
        self.params = params
        self.peak_balance = 0.0
        self.current_drawdown = 0.0

    def can_buy(self, balance_usd: float) -> bool:
        """Check if we have enough balance and haven't hit max drawdown."""
        if balance_usd < self.params.min_trade_size_usd:
            logger.debug(f"Balance {balance_usd:.2f} below min trade size {self.params.min_trade_size_usd}")
            return False
        if self.current_drawdown < -self.params.max_drawdown_pct:
            logger.warning(f"Max drawdown reached: {self.current_drawdown:.2%}")
            return False
        return True

    def compute_position_size(self, balance_usd: float, price: float) -> float:
        """Compute the quantity to buy based on position sizing."""
        amount_usd = balance_usd * self.params.position_size
        return amount_usd / price

    def compute_stop_loss(self, entry_price: float) -> float:
        """Compute stop loss price from entry price."""
        return entry_price - self.params.stop_loss_pct * entry_price

    def compute_take_profit(self, entry_price: float) -> float:
        """Compute take profit price from entry price."""
        return entry_price + self.params.take_profit_pct * entry_price

    def update_balance(self, current_balance: float) -> None:
        """Update peak balance and current drawdown."""
        if current_balance > self.peak_balance:
            self.peak_balance = current_balance
        if self.peak_balance > 0:
            self.current_drawdown = (current_balance - self.peak_balance) / self.peak_balance
