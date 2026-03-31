# Crypto Trading Bot

Bot de trading crypto modulaire avec backtesting, trading live, et stratégies ML.

Refonte complète du projet original basé sur [cette vidéo](https://www.youtube.com/watch?v=_gNIWHh539A).

## Architecture

```
src/
├── core/           # Models, enums, utils
├── data/           # Fetcher Binance, indicateurs techniques, cache Parquet
├── exchange/       # Interface exchange abstraite + client Binance
├── strategies/     # Stratégies pluggables (SMA, EMA, ML)
├── engine/         # Backtester, live trader, risk manager
└── dashboard/      # Dashboard web (Dash/Plotly) — Phase 3
```

## Installation

```bash
pip install -e ".[dev]"
cp .env.example .env  # Ajouter vos clés API Binance
```

## Utilisation

### Backtest
```bash
python main.py backtest --strategy sma_crossover --symbol BTCUSDT --start "01 January 2021"
python main.py backtest --strategy ema_crossover --symbol ETHUSDT --start "01 January 2021"
```

### Train ML Model
```bash
python main.py train --symbol ETHUSDT --start "01 January 2021"
python main.py backtest --strategy ml_trend --symbol ETHUSDT --start "01 January 2021"
```

### Live Trading
```bash
# Configurer les clés API dans .env d'abord
python main.py live --strategy sma_crossover
```

### Dashboard Web
```bash
python main.py dashboard
# Ouvrir http://127.0.0.1:8050
```

### Tests
```bash
pytest tests/ -v
```

## Stratégies disponibles

| Stratégie | Description | Paramètres |
|-----------|-------------|------------|
| `sma_crossover` | Golden/Death Cross SMA | `sma_fast=200`, `sma_slow=600` |
| `ema_crossover` | EMA crossover + SL/TP | `ema_fast=13`, `ema_slow=38`, `stop_loss=2%`, `take_profit=10%` |
| `ml_trend` | ML trend prediction (GradientBoosting) | `buy_threshold=0.6`, `sell_threshold=0.4`, `horizon=12` |

## Configuration

Toute la config est dans `config/settings.yaml`. Les clés API sont dans `.env` (jamais committées).

## Roadmap

- [x] Phase 1 : Fondation (structure modulaire, backtesting, CLI)
- [x] Phase 2 : Trading live Binance + strategie ML (GradientBoosting, 24 features, walk-forward CV)
- [x] Phase 3 : Dashboard web (Dash/Plotly - backtest lab, portfolio overview, live monitor)
