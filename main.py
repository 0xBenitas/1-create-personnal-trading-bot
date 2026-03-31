"""CLI entry point for the crypto trading bot.

Usage:
    python main.py backtest --strategy sma_crossover --symbol BTCUSDT --start "01 January 2021"
    python main.py backtest --strategy ema_crossover --symbol ETHUSDT --start "01 January 2021"
    python main.py train --strategy ml_trend --symbol ETHUSDT --start "01 January 2021"
    python main.py backtest --strategy ml_trend --symbol ETHUSDT --start "01 January 2021"
    python main.py live --strategy sma_crossover
    python main.py dashboard
"""

import argparse
import os
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv
from loguru import logger

# Load environment variables
load_dotenv()


def load_config(config_path: str = "config/settings.yaml") -> dict:
    """Load configuration from YAML file."""
    path = Path(config_path)
    if not path.exists():
        logger.error(f"Config file not found: {config_path}")
        sys.exit(1)
    with open(path) as f:
        return yaml.safe_load(f)


def cmd_backtest(args: argparse.Namespace, config: dict) -> None:
    """Run a backtest."""
    from src.data.fetcher import fetch_historical
    from src.engine.backtester import Backtester
    from src.strategies import get_strategy

    strategy_name = args.strategy or config["trading"]["strategy"]
    symbol = args.symbol or config["trading"]["symbol"]
    start_date = args.start or config["backtest"]["start_date"]
    initial_balance = config["backtest"]["initial_balance"]

    # Get strategy config
    strategy_config = config["strategies"].get(strategy_name, {})
    strategy = get_strategy(strategy_name, strategy_config)

    logger.info(f"Backtest: {strategy.name} on {symbol} from {start_date}")
    logger.info(f"Initial balance: {initial_balance} USDT")

    # Fetch data
    df = fetch_historical(symbol=symbol, start_date=start_date)

    # Run backtest
    backtester = Backtester(
        strategy=strategy,
        initial_balance=initial_balance,
        maker_fee=config["risk"]["maker_fee"],
        taker_fee=config["risk"]["taker_fee"],
    )
    result = backtester.run(df)

    # Print results
    print("\n" + "=" * 60)
    print(f"  BACKTEST RESULTS: {strategy.name}")
    print(f"  {symbol} | {start_date} -> present")
    print("=" * 60)
    print(f"  Starting balance:       {result.initial_balance:>12.2f} USDT")
    print(f"  Final balance:          {result.final_balance:>12.2f} USDT")
    print(f"  Total return:           {result.total_return_pct:>11.2f}%")
    print(f"  Buy & Hold return:      {result.buy_hold_return_pct:>11.2f}%")
    print(f"  Max drawdown:           {result.max_drawdown_pct:>11.2f}%")
    print("-" * 60)
    print(f"  Total trades:           {result.num_trades:>12d}")
    print(f"  Winning trades:         {result.num_winning:>12d}")
    print(f"  Losing trades:          {result.num_losing:>12d}")
    print(f"  Win rate:               {result.win_rate:>11.2f}%")
    print(f"  Avg winning trade:      {result.avg_win_pct:>11.2f}%")
    print(f"  Avg losing trade:       {result.avg_loss_pct:>11.2f}%")
    print(f"  Best trade:             {result.best_trade_pct:>11.2f}%")
    print(f"  Worst trade:            {result.worst_trade_pct:>11.2f}%")
    print(f"  Total fees:             {result.total_fees:>12.2f} USDT")
    print("=" * 60)


def cmd_live(args: argparse.Namespace, config: dict) -> None:
    """Run live trading."""
    from src.exchange.binance_client import BinanceExchangeClient
    from src.engine.live_trader import LiveTrader
    from src.engine.risk_manager import RiskManager, RiskParams
    from src.strategies import get_strategy

    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")

    if not api_key or not api_secret:
        logger.error("BINANCE_API_KEY and BINANCE_API_SECRET must be set in .env")
        sys.exit(1)

    strategy_name = args.strategy or config["trading"]["strategy"]
    symbol = args.symbol or config["trading"]["symbol"]

    strategy_config = config["strategies"].get(strategy_name, {})
    strategy = get_strategy(strategy_name, strategy_config)

    exchange = BinanceExchangeClient(
        api_key=api_key,
        api_secret=api_secret,
        testnet=config["exchange"].get("testnet", True),
    )

    risk_params = RiskParams(
        stop_loss_pct=config["risk"].get("stop_loss_pct", strategy_config.get("stop_loss_pct", 0.02)),
        take_profit_pct=config["risk"].get("take_profit_pct", strategy_config.get("take_profit_pct", 0.10)),
        max_drawdown_pct=config["risk"]["max_drawdown_pct"],
        min_trade_size_usd=config["risk"]["min_trade_size_usd"],
        position_size=config["risk"].get("position_size", 1.0),
    )

    trader = LiveTrader(
        exchange=exchange,
        strategy=strategy,
        risk_manager=RiskManager(risk_params),
        symbol=symbol,
        interval=config["trading"]["interval"],
    )

    logger.info(f"Starting live trading: {strategy.name} on {symbol}")
    trader.run(interval_seconds=3600)


def cmd_train(args: argparse.Namespace, config: dict) -> None:
    """Train a ML model on historical data."""
    from src.data.fetcher import fetch_historical
    from src.strategies.ml.trend_predictor import MLTrendStrategy

    symbol = args.symbol or config["trading"]["symbol"]
    start_date = args.start or config["backtest"]["start_date"]

    strategy_config = config["strategies"].get("ml_trend", {})
    strategy = MLTrendStrategy(strategy_config)

    logger.info(f"Training ML model on {symbol} from {start_date}")

    # Fetch data
    df = fetch_historical(symbol=symbol, start_date=start_date)

    # Train
    metrics = strategy.train(df)

    print("\n" + "=" * 60)
    print("  ML MODEL TRAINING RESULTS")
    print("=" * 60)
    print(f"  Samples:                {metrics['n_samples']:>12d}")
    print(f"  Features:               {metrics['n_features']:>12d}")
    print(f"  CV Accuracy (mean):     {metrics['cv_accuracy_mean']:>11.4f}")
    print(f"  CV Accuracy (std):      {metrics['cv_accuracy_std']:>11.4f}")
    print(f"  Target balance:         {metrics['target_balance']}")
    print("=" * 60)
    print(f"\n  Model saved. You can now backtest with:")
    print(f"  python main.py backtest --strategy ml_trend --symbol {symbol} --start \"{start_date}\"")


def cmd_dashboard(args: argparse.Namespace, config: dict) -> None:
    """Launch the web dashboard."""
    from src.dashboard.app import create_app

    host = config.get("dashboard", {}).get("host", "127.0.0.1")
    port = config.get("dashboard", {}).get("port", 8050)
    logger.info(f"Starting dashboard on {host}:{port}")
    app = create_app(config)
    app.run(host=host, port=port, debug=True)


def main():
    parser = argparse.ArgumentParser(description="Crypto Trading Bot")
    parser.add_argument("--config", default="config/settings.yaml", help="Path to config file")
    subparsers = parser.add_subparsers(dest="command")

    # Backtest
    bt_parser = subparsers.add_parser("backtest", help="Run a backtest")
    bt_parser.add_argument("--strategy", type=str, help="Strategy name")
    bt_parser.add_argument("--symbol", type=str, help="Trading pair (e.g., BTCUSDT)")
    bt_parser.add_argument("--start", type=str, help="Start date (e.g., '01 January 2021')")

    # Live
    live_parser = subparsers.add_parser("live", help="Run live trading")
    live_parser.add_argument("--strategy", type=str, help="Strategy name")
    live_parser.add_argument("--symbol", type=str, help="Trading pair")

    # Train ML
    train_parser = subparsers.add_parser("train", help="Train a ML model")
    train_parser.add_argument("--strategy", type=str, default="ml_trend", help="ML strategy to train")
    train_parser.add_argument("--symbol", type=str, help="Trading pair for training data")
    train_parser.add_argument("--start", type=str, help="Start date for training data")

    # Dashboard
    subparsers.add_parser("dashboard", help="Launch web dashboard")

    args = parser.parse_args()
    config = load_config(args.config)

    if args.command == "backtest":
        cmd_backtest(args, config)
    elif args.command == "live":
        cmd_live(args, config)
    elif args.command == "train":
        cmd_train(args, config)
    elif args.command == "dashboard":
        cmd_dashboard(args, config)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
