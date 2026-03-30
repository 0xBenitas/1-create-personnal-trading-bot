"""Abstract base class for trading strategies."""

from abc import ABC, abstractmethod

import pandas as pd

from src.core.models import Signal


class BaseStrategy(ABC):
    """Base class that all trading strategies must implement."""

    def __init__(self, config: dict):
        self.config = config

    @abstractmethod
    def compute_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add strategy-specific indicator columns to the DataFrame.

        Must not modify the original DataFrame — return a copy or modify in place.
        """

    @abstractmethod
    def generate_signal(self, df: pd.DataFrame, index: int) -> Signal:
        """Given the DataFrame and current row index, return a trading Signal."""

    @property
    @abstractmethod
    def required_warmup_periods(self) -> int:
        """Number of historical candles needed before this strategy produces valid signals."""

    @property
    def name(self) -> str:
        return self.__class__.__name__
