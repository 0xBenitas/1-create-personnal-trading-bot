from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from src.core.enums import Side, SignalType


@dataclass
class Signal:
    signal_type: SignalType
    price: float
    timestamp: datetime
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    confidence: float = 1.0


@dataclass
class Trade:
    entry_time: datetime
    side: Side
    entry_price: float
    quantity: float
    fee: float
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    exit_fee: float = 0.0
    pnl: Optional[float] = None
    reason: str = ""


@dataclass
class BacktestResult:
    trades: list[Trade]
    equity_curve: list[float]
    equity_dates: list[datetime]
    final_balance: float
    initial_balance: float
    total_return_pct: float
    buy_hold_return_pct: float
    max_drawdown_pct: float
    win_rate: float
    avg_win_pct: float
    avg_loss_pct: float
    total_fees: float
    best_trade_pct: float
    worst_trade_pct: float
    num_trades: int = 0
    num_winning: int = 0
    num_losing: int = 0
