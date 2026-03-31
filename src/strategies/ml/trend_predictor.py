"""ML Trend Predictor Strategy.

Uses a trained sklearn classifier to predict whether the price will go up
or down over the next N periods. Generates BUY/SELL/HOLD signals based
on prediction confidence.
"""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from loguru import logger
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import accuracy_score, classification_report

from src.core.enums import SignalType
from src.core.models import Signal
from src.strategies.base import BaseStrategy
from src.strategies.ml.feature_eng import build_features, prepare_dataset


class MLTrendStrategy(BaseStrategy):
    """ML-based trend prediction strategy.

    Config:
        model_path: Path to save/load the trained model.
        buy_threshold: Minimum P(up) to trigger a BUY (default: 0.6).
        sell_threshold: Maximum P(up) to trigger a SELL (default: 0.4).
        horizon: Lookahead periods for target (default: 12).
        lookback_periods: Feature lookback windows (default: [1, 4, 12, 24]).
        stop_loss_pct: Optional stop loss (default: 0.03).
        take_profit_pct: Optional take profit (default: 0.08).
    """

    def __init__(self, config: dict):
        super().__init__(config)
        self.model_path = config.get("model_path", "models/trend_model.pkl")
        self.buy_threshold = config.get("buy_threshold", 0.6)
        self.sell_threshold = config.get("sell_threshold", 0.4)
        self.horizon = config.get("horizon", 12)
        self.lookback_periods = config.get("lookback_periods", [1, 4, 12, 24])
        self.stop_loss_pct = config.get("stop_loss_pct", 0.03)
        self.take_profit_pct = config.get("take_profit_pct", 0.08)
        self.model = None
        self._feature_columns: list[str] | None = None

        # Try loading existing model
        self._load_model()

    def _load_model(self) -> None:
        """Load a pre-trained model from disk."""
        path = Path(self.model_path)
        if path.exists():
            data = joblib.load(path)
            self.model = data["model"]
            self._feature_columns = data["feature_columns"]
            logger.info(f"Loaded model from {path}")
        else:
            logger.debug(f"No model found at {path}")

    def train(self, df: pd.DataFrame) -> dict:
        """Train the model on historical OHLCV data.

        Uses walk-forward (TimeSeriesSplit) cross-validation to avoid look-ahead bias.

        Args:
            df: OHLCV DataFrame.

        Returns:
            Dict with training metrics.
        """
        logger.info(f"Training ML model on {len(df)} candles (horizon={self.horizon})...")

        X, y = prepare_dataset(df, horizon=self.horizon, lookback_periods=self.lookback_periods)
        self._feature_columns = list(X.columns)

        logger.info(f"Dataset: {len(X)} samples, {len(self._feature_columns)} features")
        logger.info(f"Target distribution: {y.value_counts().to_dict()}")

        # Walk-forward cross-validation
        tscv = TimeSeriesSplit(n_splits=5)
        cv_scores = []

        for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
            X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]

            model = GradientBoostingClassifier(
                n_estimators=200,
                max_depth=4,
                learning_rate=0.05,
                subsample=0.8,
                random_state=42,
            )
            model.fit(X_train, y_train)
            score = accuracy_score(y_val, model.predict(X_val))
            cv_scores.append(score)
            logger.info(f"  Fold {fold + 1}: accuracy={score:.4f}")

        # Train final model on all data
        self.model = GradientBoostingClassifier(
            n_estimators=200,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            random_state=42,
        )
        self.model.fit(X, y)

        # Save model
        path = Path(self.model_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"model": self.model, "feature_columns": self._feature_columns}, path)
        logger.info(f"Model saved to {path}")

        # Feature importance
        importances = sorted(
            zip(self._feature_columns, self.model.feature_importances_),
            key=lambda x: x[1],
            reverse=True,
        )
        logger.info("Top 10 features:")
        for name, imp in importances[:10]:
            logger.info(f"  {name}: {imp:.4f}")

        metrics = {
            "cv_accuracy_mean": round(np.mean(cv_scores), 4),
            "cv_accuracy_std": round(np.std(cv_scores), 4),
            "n_samples": len(X),
            "n_features": len(self._feature_columns),
            "target_balance": y.value_counts().to_dict(),
        }
        return metrics

    def compute_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute features as indicators (stored in separate columns)."""
        features = build_features(df, self.lookback_periods)
        for col in features.columns:
            df[col] = features[col]
        return df

    def generate_signal(self, df: pd.DataFrame, index: int) -> Signal:
        row = df.iloc[index]
        timestamp = df.index[index]
        price = row["close"]

        if self.model is None or self._feature_columns is None:
            logger.warning("No trained model available — returning HOLD")
            return Signal(signal_type=SignalType.HOLD, price=price, timestamp=timestamp)

        # Build feature vector for this row
        feature_values = []
        for col in self._feature_columns:
            val = row.get(col, np.nan)
            feature_values.append(val)

        feature_df = pd.DataFrame([feature_values], columns=self._feature_columns)

        # Skip if any feature is NaN
        if feature_df.isna().any().any():
            return Signal(signal_type=SignalType.HOLD, price=price, timestamp=timestamp)

        # Predict probability
        proba = self.model.predict_proba(feature_df)[0]
        # proba[1] = P(price goes up)
        p_up = proba[1] if len(proba) > 1 else proba[0]

        if p_up > self.buy_threshold:
            stop_loss = price - self.stop_loss_pct * price
            take_profit = price + self.take_profit_pct * price
            return Signal(
                signal_type=SignalType.BUY,
                price=price,
                timestamp=timestamp,
                stop_loss=stop_loss,
                take_profit=take_profit,
                confidence=p_up,
            )
        elif p_up < self.sell_threshold:
            return Signal(
                signal_type=SignalType.SELL,
                price=price,
                timestamp=timestamp,
                confidence=1 - p_up,
            )
        else:
            return Signal(
                signal_type=SignalType.HOLD,
                price=price,
                timestamp=timestamp,
                confidence=p_up,
            )

    @property
    def required_warmup_periods(self) -> int:
        # Need enough data for the longest feature computation (SMA50 slope with 5-period pct_change)
        return 60
