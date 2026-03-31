"""Grid Bot Engine.

Core logic for the grid trading strategy:
1. Divide a price range into N levels
2. Place buy orders at levels below current price
3. Place sell orders at levels above current price
4. When a buy fills → place a sell one level up
5. When a sell fills → place a buy one level down
6. Each buy-sell cycle captures the grid spacing as profit

This engine is exchange-agnostic — it tracks grid state and emits
order intents. The caller (backtester or live trader) handles execution.
"""

from datetime import datetime
from loguru import logger

from src.core.enums import Side, OrderStatus, GridState, MarketRegime
from src.core.models import GridLevel, GridOrder, GridConfig, GridSnapshot
from src.core.utils import calculate_grid_levels, calculate_quantity_per_grid


class GridEngine:
    """Manages grid state, tracks fills, captures profit."""

    def __init__(self, config: GridConfig):
        self.config = config
        self.state = GridState.STOPPED

        # Grid levels (set by initialize())
        self.levels: list[float] = []
        self.buy_levels: dict[float, GridLevel] = {}   # price -> GridLevel
        self.sell_levels: dict[float, GridLevel] = {}   # price -> GridLevel
        self.quantity_per_grid: float = 0.0

        # Tracking
        self.completed_orders: list[GridOrder] = []
        self.total_profit: float = 0.0
        self.total_fees: float = 0.0
        self.coin_held: float = 0.0
        self.fiat_held: float = 0.0
        self.initial_investment: float = 0.0

        # Regime
        self.current_regime: MarketRegime = MarketRegime.UNKNOWN
        self.current_chop: float = 0.0
        self.current_atr: float = 0.0

    def initialize(self, current_price: float, lower: float = 0, upper: float = 0) -> None:
        """Set up the grid around the current price.

        If lower/upper are 0, they are auto-calculated from config.
        """
        if lower <= 0 or upper <= 0:
            lower = self.config.lower_price
            upper = self.config.upper_price

        if lower <= 0 or upper <= 0:
            raise ValueError("Grid bounds must be set (or use ATR auto-calculation)")

        if lower >= upper:
            raise ValueError(f"lower_price ({lower}) must be < upper_price ({upper})")

        if current_price < lower or current_price > upper:
            logger.warning(f"Current price {current_price} outside grid [{lower}, {upper}]")

        self.levels = calculate_grid_levels(lower, upper, self.config.num_grids)
        self.quantity_per_grid = calculate_quantity_per_grid(
            self.config.total_investment,
            self.config.num_grids,
            current_price,
        )

        self.initial_investment = self.config.total_investment
        self.fiat_held = self.config.total_investment
        self.coin_held = 0.0

        # Place initial orders: buys below price, sells above
        self.buy_levels.clear()
        self.sell_levels.clear()

        for level in self.levels:
            if level < current_price:
                self.buy_levels[level] = GridLevel(
                    price=level,
                    side=Side.BUY,
                    quantity=self.quantity_per_grid,
                )
            elif level > current_price:
                # Sell orders start inactive — they activate after a buy fills
                pass

        self.state = GridState.RUNNING
        logger.info(
            f"Grid initialized: {len(self.levels)} levels "
            f"[{lower:.2f} - {upper:.2f}], "
            f"{len(self.buy_levels)} buy orders, "
            f"qty/grid={self.quantity_per_grid:.6f}"
        )

    def update(
        self,
        current_price: float,
        low: float,
        high: float,
        timestamp: datetime,
        fee_rate: float = 0.001,
    ) -> list[GridOrder]:
        """Process a new candle / price update.

        Checks if any grid levels were hit by the candle's range [low, high].
        Returns list of completed buy-sell cycles.

        Args:
            current_price: Current close price.
            low: Candle low (for checking buy fills).
            high: Candle high (for checking sell fills).
            timestamp: Current timestamp.
            fee_rate: Trading fee rate per side.

        Returns:
            List of newly completed GridOrder cycles.
        """
        if self.state != GridState.RUNNING:
            return []

        new_completions = []

        # Check buy fills (price went down to buy level)
        filled_buys = []
        for price, level in sorted(self.buy_levels.items()):
            if low <= price and level.status == OrderStatus.PENDING:
                # Buy filled
                cost = price * self.quantity_per_grid
                fee = cost * fee_rate
                if self.fiat_held >= cost + fee:
                    level.status = OrderStatus.FILLED
                    level.filled_at = timestamp
                    level.quantity = self.quantity_per_grid
                    level.fee = fee
                    self.fiat_held -= (cost + fee)
                    self.coin_held += self.quantity_per_grid
                    self.total_fees += fee
                    filled_buys.append(price)

                    # Place a sell order one level up
                    level_idx = self.levels.index(price)
                    if level_idx + 1 < len(self.levels):
                        sell_price = self.levels[level_idx + 1]
                        if sell_price not in self.sell_levels:
                            self.sell_levels[sell_price] = GridLevel(
                                price=sell_price,
                                side=Side.SELL,
                                quantity=self.quantity_per_grid,
                            )

        # Check sell fills (price went up to sell level)
        filled_sells = []
        for price, level in sorted(self.sell_levels.items()):
            if high >= price and level.status == OrderStatus.PENDING:
                if self.coin_held >= self.quantity_per_grid * 0.999:  # small tolerance
                    # Sell filled
                    revenue = price * self.quantity_per_grid
                    fee = revenue * fee_rate
                    level.status = OrderStatus.FILLED
                    level.filled_at = timestamp
                    level.quantity = self.quantity_per_grid
                    level.fee = fee
                    self.fiat_held += (revenue - fee)
                    self.coin_held -= self.quantity_per_grid
                    self.total_fees += fee
                    filled_sells.append(price)

                    # Find the matching buy (one level down)
                    level_idx = self.levels.index(price)
                    if level_idx - 1 >= 0:
                        buy_price = self.levels[level_idx - 1]
                        buy_level = self.buy_levels.get(buy_price)
                        if buy_level and buy_level.status == OrderStatus.FILLED:
                            # Complete cycle
                            order = GridOrder(
                                buy_price=buy_price,
                                sell_price=price,
                                quantity=self.quantity_per_grid,
                                buy_time=buy_level.filled_at,
                                sell_time=timestamp,
                                buy_fee=buy_level.fee,
                                sell_fee=fee,
                            )
                            self.completed_orders.append(order)
                            self.total_profit += order.net_profit
                            new_completions.append(order)

                            # Reset the buy level for reuse
                            buy_level.status = OrderStatus.PENDING
                            buy_level.filled_at = None

                    # Remove the sell level (will be re-created on next buy fill)
                    del self.sell_levels[price]

        # Re-place buy orders at sold levels (one level down from each sell)
        for sell_price in filled_sells:
            level_idx = self.levels.index(sell_price)
            if level_idx - 1 >= 0:
                buy_price = self.levels[level_idx - 1]
                if buy_price in self.buy_levels:
                    self.buy_levels[buy_price].status = OrderStatus.PENDING

        return new_completions

    def update_regime(self, choppiness: float, atr: float) -> None:
        """Update market regime based on choppiness index.

        If regime_filter is enabled, pause the grid in trending markets.
        """
        self.current_chop = choppiness
        self.current_atr = atr

        if choppiness > self.config.chop_threshold:
            self.current_regime = MarketRegime.RANGING
            if self.state == GridState.PAUSED:
                self.state = GridState.RUNNING
                logger.info(f"Grid RESUMED — market ranging (chop={choppiness:.1f})")
        else:
            self.current_regime = MarketRegime.TRENDING
            if self.config.regime_filter and self.state == GridState.RUNNING:
                self.state = GridState.PAUSED
                logger.info(f"Grid PAUSED — market trending (chop={choppiness:.1f})")

    def rebalance(self, current_price: float) -> None:
        """Reposition the grid when price breaks out of the range.

        Called when current_price is outside [lower, upper].
        Cancels existing orders and creates a new grid centered on current_price.
        """
        if not self.config.rebalance_on_breakout:
            return

        if not self.levels:
            return

        lower = self.levels[0]
        upper = self.levels[-1]

        if lower <= current_price <= upper:
            return  # still within range

        logger.info(f"Price {current_price:.2f} broke out of [{lower:.2f}, {upper:.2f}] — rebalancing grid")

        # Calculate new range using ATR if available
        if self.config.use_atr_spacing and self.current_atr > 0:
            half_range = self.current_atr * self.config.atr_multiplier
            new_lower = current_price - half_range
            new_upper = current_price + half_range
        else:
            # Maintain same range width, re-center
            width = upper - lower
            new_lower = current_price - width / 2
            new_upper = current_price + width / 2

        new_lower = max(new_lower, current_price * 0.5)  # sanity check

        # Liquidate coins at current price before rebalancing
        if self.coin_held > 0:
            self.fiat_held += self.coin_held * current_price
            self.coin_held = 0.0

        # Re-initialize
        self.config.total_investment = self.fiat_held
        self.initialize(current_price, new_lower, new_upper)

    def get_snapshot(self, current_price: float, timestamp: datetime) -> GridSnapshot:
        """Get current state for monitoring/dashboard."""
        active_buys = sum(1 for l in self.buy_levels.values() if l.status == OrderStatus.PENDING)
        active_sells = sum(1 for l in self.sell_levels.values() if l.status == OrderStatus.PENDING)

        unrealized = self.coin_held * current_price
        total_value = self.fiat_held + unrealized
        roi = ((total_value - self.initial_investment) / self.initial_investment * 100
               if self.initial_investment > 0 else 0)

        return GridSnapshot(
            timestamp=timestamp,
            state=self.state.value,
            current_price=current_price,
            lower_price=self.levels[0] if self.levels else 0,
            upper_price=self.levels[-1] if self.levels else 0,
            num_grids=len(self.levels),
            active_buy_orders=active_buys,
            active_sell_orders=active_sells,
            filled_cycles=len(self.completed_orders),
            total_profit=round(self.total_profit, 4),
            total_fees=round(self.total_fees, 4),
            investment=self.initial_investment,
            coin_held=round(self.coin_held, 8),
            fiat_held=round(self.fiat_held, 4),
            unrealized_pnl=round(unrealized - (self.initial_investment - self.fiat_held), 4),
            market_regime=self.current_regime.value,
            choppiness=round(self.current_chop, 2),
            atr=round(self.current_atr, 2),
            roi_pct=round(roi, 4),
        )

    @property
    def total_value_at(self) -> float:
        """Get total value calculator (needs current price)."""
        return self.fiat_held  # call with price for full value

    def value_at_price(self, price: float) -> float:
        """Total portfolio value at a given price."""
        return self.fiat_held + self.coin_held * price
