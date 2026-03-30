"""Live trading engine.

Migrated from live-ftx.py, now exchange-agnostic via ExchangeClient interface.
"""

import time

from loguru import logger

from src.core.enums import Side, OrderType, SignalType
from src.core.utils import truncate
from src.engine.risk_manager import RiskManager
from src.engine.portfolio import Portfolio
from src.exchange.base import ExchangeClient
from src.strategies.base import BaseStrategy


class LiveTrader:
    """Live trading engine that executes strategy signals on a real exchange."""

    def __init__(
        self,
        exchange: ExchangeClient,
        strategy: BaseStrategy,
        risk_manager: RiskManager,
        symbol: str = "BTCUSDT",
        fiat_asset: str = "USDT",
        crypto_asset: str = "BTC",
        interval: str = "1h",
        truncate_decimals: int = 4,
    ):
        self.exchange = exchange
        self.strategy = strategy
        self.risk_manager = risk_manager
        self.symbol = symbol
        self.fiat_asset = fiat_asset
        self.crypto_asset = crypto_asset
        self.interval = interval
        self.truncate_decimals = truncate_decimals
        self.portfolio = Portfolio(
            fiat_symbol=fiat_asset,
            coin_symbol=crypto_asset,
        )

    def tick(self) -> None:
        """Execute one trading cycle: fetch data, compute signal, execute order."""
        logger.info(f"--- Tick: {self.symbol} ---")

        # 1. Fetch recent candles
        limit = self.strategy.required_warmup_periods + 50
        df = self.exchange.get_klines(self.symbol, self.interval, limit=limit)
        logger.info(f"Fetched {len(df)} candles")

        # 2. Compute indicators
        df = self.strategy.compute_indicators(df)

        # 3. Generate signal (use previous completed candle, not current)
        signal = self.strategy.generate_signal(df, -2)
        logger.info(f"Signal: {signal.signal_type.value} at {signal.price}")

        # 4. Get current balances
        fiat_balance = self.exchange.get_balance(self.fiat_asset)
        crypto_balance = self.exchange.get_balance(self.crypto_asset)
        current_price = df.iloc[-1]["close"]
        logger.info(f"Balances: {fiat_balance} {self.fiat_asset}, {crypto_balance} {self.crypto_asset}")

        # 5. Execute based on signal
        if signal.signal_type == SignalType.BUY and self.risk_manager.can_buy(fiat_balance):
            quantity = self.risk_manager.compute_position_size(fiat_balance, current_price)
            quantity_str = truncate(quantity, self.truncate_decimals)
            quantity_float = float(quantity_str)

            if quantity_float > 0:
                order = self.exchange.place_order(
                    symbol=self.symbol,
                    side=Side.BUY,
                    order_type=OrderType.MARKET,
                    quantity=quantity_float,
                )
                logger.info(f"BUY order executed: {quantity_float} {self.crypto_asset}")

        elif signal.signal_type == SignalType.SELL and crypto_balance > 0.0001:
            quantity_str = truncate(crypto_balance, self.truncate_decimals)
            quantity_float = float(quantity_str)

            if quantity_float > 0:
                order = self.exchange.place_order(
                    symbol=self.symbol,
                    side=Side.SELL,
                    order_type=OrderType.MARKET,
                    quantity=quantity_float,
                )
                logger.info(f"SELL order executed: {quantity_float} {self.crypto_asset}")

        else:
            logger.info("No opportunity")

        # Update risk manager
        total_value = fiat_balance + crypto_balance * current_price
        self.risk_manager.update_balance(total_value)

    def run(self, interval_seconds: int = 3600) -> None:
        """Main trading loop. Runs tick() every interval_seconds."""
        logger.info(f"Starting live trader for {self.symbol} (interval: {interval_seconds}s)")
        while True:
            try:
                self.tick()
            except Exception as e:
                logger.error(f"Error during tick: {e}")
            logger.info(f"Sleeping {interval_seconds}s until next tick...")
            time.sleep(interval_seconds)
