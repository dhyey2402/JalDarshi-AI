"""
Flood Prediction Engine — Orchestration Layer
==============================================
Clean, modular interface for the multi-variable flood prediction pipeline.

This module is the single entry point for all flood risk prediction work:
  - Assembles all forecasted variables (rain, river, soil)
  - Runs feature engineering
  - Calls the ML ensemble for probability scores
  - Attaches confidence + uncertainty metadata
  - Returns structured DayForecast objects

Usage (from Django tasks):
    from services.prediction_engine import predict_flood_risk, evaluate_flood_prediction
    results = predict_flood_risk(location_id, historical_df, forecast_weather_df)

Author: Senior AI/ML Engineering Team
Version: 4.0 (Multi-Variable)
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from typing import List, Optional
import warnings

warnings.filterwarnings('ignore')


# ─── Public type alias ────────────────────────────────────────────────────────
DayForecast = dict  # See schema below

# DayForecast schema:
# {
#   "day": int,                    e.g. 1
#   "date": str,                   e.g. "2026-03-30"
#   "rain_mm": float,              avg hourly rainfall (mm)
#   "max_rain_mm": float,
#   "river_m": float,              avg river level (m)
#   "max_river_m": float,
#   "soil_saturation": float,      0.0 – 1.0
#   "flood_probability": float,    0.0 – 1.0 (ML model output)
#   "max_flood_probability": float,
#   "risk_level": "LOW"|"MEDIUM"|"HIGH",
#   "confidence": float,           0.0 – 1.0
#   "low_confidence": bool,
#   "forecast_variance": float,
#   "rain_trend": str,             "Dry"|"Light"|"Moderate"|"Heavy"|"Extreme"
#   # backward-compat keys:
#   "avg_rainfall_mm": float,
#   "max_rainfall_mm": float,
# }


# ══════════════════════════════════════════════════════════════════════════════
# MAIN INTERFACE
# ══════════════════════════════════════════════════════════════════════════════

def predict_flood_risk(
    location_id: int,
    historical_df: pd.DataFrame,
    forecast_weather_df: Optional[pd.DataFrame],
    ml_model=None,
    feature_engineer_instance=None,
) -> List[DayForecast]:
    """
    Full 7-day multi-variable flood risk prediction pipeline.

    Parameters
    ----------
    location_id           : int — used only for logging
    historical_df         : pd.DataFrame — 10-day hourly weather history
                            Required cols: [timestamp, rainfall_intensity,
                                            temperature, humidity]
    forecast_weather_df   : pd.DataFrame or None — Open-Meteo 7-day forecast
                            Optional cols: [timestamp, precipitation_forecast,
                                            temperature, humidity]
    ml_model              : trained model instance (optional — uses global)
    feature_engineer_instance : AdvancedFeatureEngineer (optional — uses global)

    Returns
    -------
    List of 7 DayForecast dicts
    """
    # ── Lazy imports to avoid circular dependencies ───────────────────────────
    from services.advanced_ml_model import advanced_model
    from services.feature_engineering import feature_engineer as global_fe
    from services.forecasting_engine import FloodForecastingEngine

    model = ml_model or advanced_model
    fe = feature_engineer_instance or global_fe

    if model.model is None:
        model.load_model()
    if model.model is None:
        print("[PredictionEngine] Model not found — training now ...")
        model.train_advanced_model(fe)

    engine = FloodForecastingEngine(ml_model=model, feature_engineer=fe)
    results = engine.forecast_7day_flood_risk(location_id, historical_df, forecast_weather_df)

    return results


# ══════════════════════════════════════════════════════════════════════════════
# EVALUATION INTERFACES
# ══════════════════════════════════════════════════════════════════════════════

def evaluate_flood_prediction(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_proba: np.ndarray,
    class_names: List[str] = None,
) -> dict:
    """
    Comprehensive evaluation of the flood prediction model.

    Computes:
      - Accuracy
      - Per-class Precision, Recall, F1
      - Confusion matrix
      - Macro / weighted averages
      - AUC-ROC (one-vs-rest for multiclass)

    Parameters
    ----------
    y_true       : array of true labels (0/1/2 for LOW/MEDIUM/HIGH)
    y_pred       : array of predicted labels
    y_proba      : 2-D array of class probabilities, shape (n, n_classes)
    class_names  : list of label names (default ['LOW', 'MEDIUM', 'HIGH'])

    Returns
    -------
    dict — all metrics, JSON-serialisable
    """
    from sklearn.metrics import (
        accuracy_score, precision_score, recall_score, f1_score,
        confusion_matrix, classification_report, roc_auc_score,
    )

    if class_names is None:
        class_names = ['LOW', 'MEDIUM', 'HIGH']

    accuracy = float(accuracy_score(y_true, y_pred))

    precision_per_class = precision_score(y_true, y_pred, average=None, zero_division=0)
    recall_per_class    = recall_score(y_true, y_pred, average=None, zero_division=0)
    f1_per_class        = f1_score(y_true, y_pred, average=None, zero_division=0)

    cm = confusion_matrix(y_true, y_pred).tolist()

    # AUC-ROC (one-vs-rest)
    roc_auc = None
    if y_proba is not None and y_proba.ndim == 2:
        try:
            roc_auc = float(roc_auc_score(y_true, y_proba, multi_class='ovr', average='macro'))
        except Exception:
            pass

    result = {
        'accuracy':              round(accuracy, 4),
        'confusion_matrix':      cm,
        'roc_auc_macro':         round(roc_auc, 4) if roc_auc else None,
        'precision': {
            name: round(float(v), 4)
            for name, v in zip(class_names, precision_per_class)
        },
        'recall': {
            name: round(float(v), 4)
            for name, v in zip(class_names, recall_per_class)
        },
        'f1': {
            name: round(float(v), 4)
            for name, v in zip(class_names, f1_per_class)
        },
        'precision_macro':  round(float(precision_score(y_true, y_pred, average='macro', zero_division=0)), 4),
        'recall_macro':     round(float(recall_score(y_true, y_pred, average='macro', zero_division=0)), 4),
        'f1_macro':         round(float(f1_score(y_true, y_pred, average='macro', zero_division=0)), 4),
        'f1_weighted':      round(float(f1_score(y_true, y_pred, average='weighted', zero_division=0)), 4),
        'class_names':      class_names,
        'n_samples':        int(len(y_true)),
    }

    # Pretty print
    print("\n" + "=" * 65)
    print("  FLOOD PREDICTION MODEL EVALUATION")
    print("=" * 65)
    print(f"  Accuracy   : {accuracy:.2%}")
    if roc_auc:
        print(f"  AUC-ROC    : {roc_auc:.4f}")
    print(f"  F1 (macro) : {result['f1_macro']:.4f}")
    print(f"  F1 (wt'd)  : {result['f1_weighted']:.4f}")
    print("\n  Per-class metrics:")
    for name in class_names:
        print(f"    {name:6s}  P={result['precision'][name]:.3f}  "
              f"R={result['recall'][name]:.3f}  F1={result['f1'][name]:.3f}")
    print("\n  Confusion Matrix (rows=true, cols=pred):")
    header = "        " + "  ".join(f"{n:>6}" for n in class_names)
    print(header)
    for i, row in enumerate(cm):
        print(f"  {class_names[i]:6s} " + "  ".join(f"{v:>6}" for v in row))
    print("=" * 65)

    return result


def evaluate_forecast_accuracy(
    arima_series: np.ndarray,
    reference_series: np.ndarray,
    actuals: Optional[np.ndarray] = None,
    variable_name: str = "rainfall",
) -> dict:
    """
    Evaluate a time-series forecast using MAE and RMSE.

    Thin wrapper around FloodForecastingEngine.evaluate_forecast() for
    external callers who don't have an engine instance.

    Parameters
    ----------
    arima_series      : ARIMA forecast values
    reference_series  : Open-Meteo or alternative reference
    actuals           : True observed values (optional)
    variable_name     : label for logging

    Returns
    -------
    dict with mae, rmse, etc.
    """
    from services.forecasting_engine import FloodForecastingEngine
    # Temporary engine — no ML model needed for evaluation only
    engine = FloodForecastingEngine(ml_model=None, feature_engineer=None)
    return engine.evaluate_forecast(arima_series, reference_series, actuals, variable_name)


# ══════════════════════════════════════════════════════════════════════════════
# UTILITY: Format results for API response
# ══════════════════════════════════════════════════════════════════════════════

def format_forecast_for_api(
    daily_forecast: List[DayForecast],
    include_metrics: bool = True,
) -> dict:
    """
    Wrap a 7-day forecast list in the standard API response envelope.

    Adds:
      - summary statistics (overall risk level, avg confidence)
      - uncertainty flag if multiple days are low confidence

    Parameters
    ----------
    daily_forecast  : output from predict_flood_risk()
    include_metrics : whether to include aggregate summary section

    Returns
    -------
    dict suitable for JSON serialisation
    """
    if not daily_forecast:
        return {'forecast_days': [], 'summary': {}}

    risk_map   = {'LOW': 0, 'MEDIUM': 1, 'HIGH': 2}
    risk_names = ['LOW', 'MEDIUM', 'HIGH']

    max_risk_val  = max(risk_map.get(d['risk_level'], 0) for d in daily_forecast)
    avg_conf      = np.mean([d.get('confidence', 0.7) for d in daily_forecast])
    low_conf_days = sum(1 for d in daily_forecast if d.get('low_confidence', False))

    result = {
        'forecast_days': daily_forecast,
    }

    if include_metrics:
        result['summary'] = {
            'peak_risk_level':     risk_names[max_risk_val],
            'avg_confidence':      round(float(avg_conf), 3),
            'low_confidence_days': low_conf_days,
            'high_risk_days':      sum(1 for d in daily_forecast if d['risk_level'] == 'HIGH'),
            'medium_risk_days':    sum(1 for d in daily_forecast if d['risk_level'] == 'MEDIUM'),
            'system_alert':        low_conf_days >= 3 or max_risk_val == 2,
        }

    return result
