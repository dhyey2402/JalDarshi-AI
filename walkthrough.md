# Flood Prediction System — v4.0 Upgrade Walkthrough

## What Was Built

The system was upgraded from:
> ⚠️ Single-variable ARIMA on rainfall → direct risk mapping

To:
> ✅ Multi-variable AI pipeline: **Rain + River + Soil → 70+ features → XGBoost Ensemble → Flood Probability**

---

## Files Changed / Created

| File | Status | Summary |
|---|---|---|
| [services/forecasting_engine.py](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py) | **Replaced** | 6 new functions, multi-variable ARIMA, confidence scoring |
| [services/feature_engineering.py](file:///c:/Users/Admin/Downloads/test/archive/backend/services/feature_engineering.py) | **Replaced** | 70+ features (added river, soil, compound interactions) |
| [services/prediction_engine.py](file:///c:/Users/Admin/Downloads/test/archive/backend/services/prediction_engine.py) | **New** | Clean orchestration + full evaluation metrics |
| [services/advanced_ml_model.py](file:///c:/Users/Admin/Downloads/test/archive/backend/services/advanced_ml_model.py) | **Upgraded** | Training data now includes river + soil; full evaluation |
| [prediction/tasks.py](file:///c:/Users/Admin/Downloads/test/archive/backend/prediction/tasks.py) | **Updated** | Uses [predict_flood_risk()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/prediction_engine.py#60-104) from prediction_engine, v4.0 |
| [test_multivar_pipeline.py](file:///c:/Users/Admin/Downloads/test/archive/backend/test_multivar_pipeline.py) | **New** | Standalone validation — 35 tests |

---

## Pipeline Architecture

```
Open-Meteo Historical (10d)
        │
        ├──► estimate_river_level()          [hydrological model]
        │         BASE + α·cum24h + β·cum72h + γ·lag1h
        │
        ├──► compute_soil_saturation()       [physics index]
        │         0.65·(cum10d/300) + 0.35·(humidity/100)
        │
        ├──► forecast_rainfall()             [ARIMA auto-order]
        │
        ├──► forecast_river_level()          [ARIMA + rain correction]
        │
        └──► forecast_soil_saturation()      [physics-trend extrapolation]
                    ↓
        generate_future_features()          [70+ feature vectors per hour]
                    ↓
        XGBoost + RandomForest + GBoost     [soft voting ensemble]
                    ↓
        Flood Probability (0–1) per hour
                    ↓
        Daily aggregation → risk_level + confidence + low_confidence flag
```

---

## New Output Format (per day)

```json
{
  "day": "Day 1",
  "date": "2026-03-30",
  "rain_mm": 22.4,
  "max_rain_mm": 35.0,
  "river_m": 5.1,
  "max_river_m": 6.2,
  "soil_saturation": 0.78,
  "flood_probability": 0.72,
  "max_flood_probability": 0.81,
  "risk_level": "HIGH",
  "confidence": 0.84,
  "low_confidence": false,
  "forecast_variance": 0.032
}
```

---

## New Feature Groups

| Group | Count | Key Features |
|---|---|---|
| Rainfall | ~35 | rolling stats (3–168h), lags (1–72h), spikes, events |
| River Level | ~12 | current, rolling, lags, alert flags (action/flood/major) |
| Soil Saturation | ~9 | current, trend, saturated flag, lag-24h |
| Compound Interactions | 5 | rain×river, rain×soil, triple compound, saturation index |
| Temperature + Humidity | ~12 | rolling, change, high-humidity indicator |
| Time | ~9 | hour/day/month cyclic encoding |
| **Total** | **≥ 70** | |

---

## Evaluation Metrics — Available After Re-Training

### Forecasting Model
```python
from services.prediction_engine import evaluate_forecast_accuracy
metrics = evaluate_forecast_accuracy(arima_vals, openmeteo_vals, variable_name="rainfall")
# → { mae_vs_reference: float, rmse_vs_reference: float, forecast_variance: float, ... }
```

### Flood Prediction Model
```python
from services.prediction_engine import evaluate_flood_prediction
metrics = evaluate_flood_prediction(y_true, y_pred, y_proba)
# → { accuracy, precision: {LOW, MEDIUM, HIGH}, recall: {...}, f1: {...},
#     confusion_matrix: [[...]], roc_auc_macro, f1_macro, f1_weighted }
```

---

## Test Results

```
35/35 passed ✅

Group 1 — Feature Engineering       ✅ (8/8)
Group 2 — Forecasting Engine        ✅ (14/14)
Group 3 — Prediction Engine / Eval  ✅ (8/8)
Group 4 — ML Training Data          ✅ (3/3)
Group 5 — Output Format             ✅ (7/7)
```

---

## ❗ Action Required: Re-Train the Model

The upgraded training data includes `river_level_estimated` and [soil_saturation](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py#295-322). The existing saved model was trained on the old schema and **must be retrained** to use the new features:

```bash
cd c:\Users\Admin\Downloads\test\archive\backend
python train_model.py
```

Or trigger via Django management command:
```bash
python manage.py shell -c "
from services.advanced_ml_model import advanced_model
from services.feature_engineering import feature_engineer
advanced_model.train_advanced_model(feature_engineer)
"
```

After retraining you will see:
```
ADVANCED FLOOD PREDICTION MODEL TRAINING (v4.0 - Multi-Variable)
...
Model saved | Features: 70+ | v4.0 Multi-Variable
```
