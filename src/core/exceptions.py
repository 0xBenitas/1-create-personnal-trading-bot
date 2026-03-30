class TradingBotError(Exception):
    """Base exception for the trading bot."""


class InsufficientBalanceError(TradingBotError):
    """Raised when there is not enough balance to execute a trade."""


class OrderFailedError(TradingBotError):
    """Raised when an order fails to execute on the exchange."""


class DataFetchError(TradingBotError):
    """Raised when data fetching from an exchange fails."""


class StrategyError(TradingBotError):
    """Raised when a strategy encounters an error."""


class ConfigError(TradingBotError):
    """Raised when configuration is invalid or missing."""
