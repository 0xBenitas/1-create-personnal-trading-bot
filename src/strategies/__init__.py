"""Strategy registry.

Maps strategy names (from config) to their implementation classes.
"""

from src.strategies.base import BaseStrategy
from src.strategies.sma_crossover import SMACrossoverStrategy
from src.strategies.ema_crossover import EMACrossoverStrategy
from src.strategies.ml.trend_predictor import MLTrendStrategy


STRATEGY_REGISTRY: dict[str, type[BaseStrategy]] = {
    "sma_crossover": SMACrossoverStrategy,
    "ema_crossover": EMACrossoverStrategy,
    "ml_trend": MLTrendStrategy,
}


def get_strategy(name: str, config: dict) -> BaseStrategy:
    """Instantiate a strategy by name with the given config."""
    if name not in STRATEGY_REGISTRY:
        available = ", ".join(STRATEGY_REGISTRY.keys())
        raise ValueError(f"Unknown strategy '{name}'. Available: {available}")
    return STRATEGY_REGISTRY[name](config)
