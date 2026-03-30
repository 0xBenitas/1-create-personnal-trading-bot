"""Backtesting engine.

Migrated from Complete_backtest.ipynb cell 9.
Supports any BaseStrategy with optional stop loss and take profit.
"""

import pandas as pd
from loguru import logger

from src.core.enums import Side, SignalType
from src.core.models import BacktestResult, Trade
from src.strategies.base import BaseStrategy


class Backtester:
    """Event-driven backtesting engine."""

    def __init__(
        self,
        strategy: BaseStrategy,
        initial_balance: float = 1000.0,
        maker_fee: float = 0.0005,
        taker_fee: float = 0.0007,
    ):
        self.strategy = strategy
        self.initial_balance = initial_balance
        self.maker_fee = maker_fee
        self.taker_fee = taker_fee

    def run(self, df: pd.DataFrame) -> BacktestResult:
        """Run backtest on the given OHLCV DataFrame.

        Returns a BacktestResult with all performance metrics.
        """
        # Compute indicators
        df = self.strategy.compute_indicators(df.copy())

        # State variables (matching Complete_backtest.ipynb)
        fiat = self.initial_balance
        coins = 0.0
        wallet = self.initial_balance
        last_ath = 0.0
        stop_loss = 0.0
        take_profit = float("inf")
        buy_ready = True

        # Tracking
        trades: list[Trade] = []
        equity_curve: list[float] = []
        equity_dates: list = []
        total_fees = 0.0
        current_trade: Trade | None = None

        for i in range(len(df)):
            row = df.iloc[i]
            timestamp = df.index[i]
            signal = self.strategy.generate_signal(df, i)

            # --- BUY ---
            if signal.signal_type == SignalType.BUY and fiat > 0 and buy_ready:
                buy_price = row["close"]
                coins = fiat / buy_price
                fee = self.taker_fee * coins
                coins -= fee
                fee_usd = fee * buy_price
                total_fees += fee_usd
                fiat = 0.0

                # Set SL/TP from signal if provided
                if signal.stop_loss is not None:
                    stop_loss = signal.stop_loss
                else:
                    stop_loss = 0.0
                if signal.take_profit is not None:
                    take_profit = signal.take_profit
                else:
                    take_profit = float("inf")

                wallet = coins * row["close"]
                if wallet > last_ath:
                    last_ath = wallet

                current_trade = Trade(
                    entry_time=timestamp,
                    side=Side.BUY,
                    entry_price=buy_price,
                    quantity=coins,
                    fee=fee_usd,
                    reason="Buy Market",
                )

            # --- STOP LOSS ---
            elif coins > 0 and row["low"] < stop_loss:
                sell_price = stop_loss
                fiat = coins * sell_price
                fee = self.maker_fee * fiat
                fiat -= fee
                total_fees += fee
                coins = 0.0
                buy_ready = False

                wallet = fiat
                if wallet > last_ath:
                    last_ath = wallet

                if current_trade:
                    current_trade.exit_time = timestamp
                    current_trade.exit_price = sell_price
                    current_trade.exit_fee = fee
                    current_trade.pnl = wallet - (current_trade.entry_price * current_trade.quantity)
                    current_trade.reason = "Sell Stop Loss"
                    trades.append(current_trade)
                    current_trade = None

            # --- TAKE PROFIT ---
            elif coins > 0 and row["high"] > take_profit:
                sell_price = take_profit
                fiat = coins * sell_price
                fee = self.maker_fee * fiat
                fiat -= fee
                total_fees += fee
                coins = 0.0
                buy_ready = False

                wallet = fiat
                if wallet > last_ath:
                    last_ath = wallet

                if current_trade:
                    current_trade.exit_time = timestamp
                    current_trade.exit_price = sell_price
                    current_trade.exit_fee = fee
                    current_trade.pnl = wallet - (current_trade.entry_price * current_trade.quantity)
                    current_trade.reason = "Sell Take Profit"
                    trades.append(current_trade)
                    current_trade = None

            # --- SELL MARKET ---
            elif signal.signal_type == SignalType.SELL:
                buy_ready = True
                if coins > 0:
                    sell_price = row["close"]
                    fiat = coins * sell_price
                    fee = self.taker_fee * fiat
                    fiat -= fee
                    total_fees += fee
                    coins = 0.0

                    wallet = fiat
                    if wallet > last_ath:
                        last_ath = wallet

                    if current_trade:
                        current_trade.exit_time = timestamp
                        current_trade.exit_price = sell_price
                        current_trade.exit_fee = fee
                        current_trade.pnl = wallet - (current_trade.entry_price * current_trade.quantity)
                        current_trade.reason = "Sell Market"
                        trades.append(current_trade)
                        current_trade = None

            # Track equity
            current_wallet = fiat + coins * row["close"]
            equity_curve.append(current_wallet)
            equity_dates.append(timestamp)

        # Final wallet value
        final_balance = fiat + coins * df.iloc[-1]["close"]

        # Compute stats
        return self._compute_stats(trades, equity_curve, equity_dates, final_balance, total_fees, df)

    def _compute_stats(
        self,
        trades: list[Trade],
        equity_curve: list[float],
        equity_dates: list,
        final_balance: float,
        total_fees: float,
        df: pd.DataFrame,
    ) -> BacktestResult:
        """Compute performance statistics from the trade list."""
        # Completed trades (those with exits)
        completed = [t for t in trades if t.exit_price is not None]

        # Trade returns
        returns = []
        for t in completed:
            ret_pct = ((t.exit_price - t.entry_price) / t.entry_price) * 100
            returns.append(ret_pct)

        winning = [r for r in returns if r > 0]
        losing = [r for r in returns if r <= 0]

        # Buy and hold
        ini_close = df.iloc[0]["close"]
        last_close = df.iloc[-1]["close"]
        buy_hold_pct = ((last_close - ini_close) / ini_close) * 100

        # Total return
        total_return_pct = ((final_balance - self.initial_balance) / self.initial_balance) * 100

        # Max drawdown from equity curve
        max_drawdown = 0.0
        peak = equity_curve[0] if equity_curve else 0
        for val in equity_curve:
            if val > peak:
                peak = val
            dd = (val - peak) / peak if peak > 0 else 0
            if dd < max_drawdown:
                max_drawdown = dd

        return BacktestResult(
            trades=completed,
            equity_curve=equity_curve,
            equity_dates=equity_dates,
            final_balance=round(final_balance, 2),
            initial_balance=self.initial_balance,
            total_return_pct=round(total_return_pct, 2),
            buy_hold_return_pct=round(buy_hold_pct, 2),
            max_drawdown_pct=round(max_drawdown * 100, 2),
            win_rate=round(len(winning) / len(completed) * 100, 2) if completed else 0.0,
            avg_win_pct=round(sum(winning) / len(winning), 2) if winning else 0.0,
            avg_loss_pct=round(sum(losing) / len(losing), 2) if losing else 0.0,
            total_fees=round(total_fees, 2),
            best_trade_pct=round(max(returns), 2) if returns else 0.0,
            worst_trade_pct=round(min(returns), 2) if returns else 0.0,
            num_trades=len(completed),
            num_winning=len(winning),
            num_losing=len(losing),
        )
