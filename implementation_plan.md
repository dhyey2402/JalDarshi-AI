# Upgrade: Multi-Variable AI Flood Forecasting System

## Background

The current system uses ARIMA only on rainfall, maps rainfall → flood risk directly, and lacks evaluation metrics. The upgrade turns it into a proper multi-variable, feature-driven AI pipeline:

```
Historical Data (10d) → Feature Engineering → Multi-Var Forecasting (ARIMA × 3)
  → Future Feature Vectors → XGBoost Ensemble → Flood Probability (0–1) → LOW/MEDIUM/HIGH
```

## Proposed Changes

---

### Core Services

#### [MODIFY] [forecasting_engine.py](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py)

Major upgrade to the forecasting engine:

- **Keep** [forecast_rainfall_arima()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py#66-115) — refactors into a cleaner [forecast_rainfall()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py#66-115) public function
- **Add** `estimate_river_level(historical_df)` — derives an hourly river-level series using:
  - Lagged rainfall (t-1 … t-6) weighted sum simulating hydrological response
  - Cumulative 24h/72h rainfall scaled to realistic river height (m)
  - Formula: `river = base + α·cum24 + β·cum72 + γ·lag_rain` (coefficients tuned to Open-Meteo rainfall distributions)
- **Add** `forecast_river_level(derived_river_series, future_rainfall_df)` — fits ARIMA on derived river series, forecasts 168h ahead, blends with rainfall-driven carry-forward
- **Add** `compute_soil_saturation(historical_df)` — computes saturation index (0–1):
  - `sat = clip(0.6·cum_rain_10d/200 + 0.4·humidity/100, 0, 1)`
- **Add** `forecast_soil_saturation(sat_series, future_rainfall_df)` — linear trend extrapolation on saturation, driven by future rainfall
- **Add** `evaluate_forecast(arima_forecast, openmeteo_forecast, actuals=None)` — computes MAE/RMSE between ARIMA and Open-Meteo rainfall forecasts; returns dict with metrics and model uncertainty
- **Refactor** [combine_historical_and_forecast()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py#116-165) — now returns `future_df` with columns: `rainfall_intensity, temperature, humidity, river_level_estimated, soil_saturation`
- **Refactor** [forecast_7day_flood_risk()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py#166-258) — calls new `generate_future_features()` from feature engineering, then passes through advanced ML model

#### [MODIFY] [feature_engineering.py](file:///c:/Users/Admin/Downloads/test/archive/backend/services/feature_engineering.py)

- **Add river level features** (when `river_level_estimated` column present):
  - `river_level_current`, `river_level_mean_{24,72}h`, `river_level_max_24h`
  - `river_level_lag_{1,6,24}h`, `river_level_change_6h`
  - `river_above_warning` flag (> 5m threshold)
- **Add soil saturation features** (when `soil_saturation` column present):
  - `soil_saturation_current`, `soil_saturation_mean_24h`
  - `soil_saturated_flag` (> 0.8)
  - `soil_saturation_trend_6h` (diff)
- **Add** `generate_future_features(future_df)` — convenience wrapper that calls [engineer_features()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/feature_engineering.py#14-134) on forecast dataframe and returns feature matrix aligned with training schema

#### [NEW] [prediction_engine.py](file:///c:/Users/Admin/Downloads/test/archive/backend/services/prediction_engine.py)

New orchestration module with clean function interface:

```python
predict_flood_risk(location_id, historical_df, forecast_weather_df) -> List[DayForecast]
```

Each `DayForecast`:
```json
{
  "day": 1,
  "date": "2026-03-30",
  "rain_mm": 22.4,
  "river_m": 5.1,
  "soil_saturation": 0.78,
  "flood_probability": 0.72,
  "risk_level": "HIGH",
  "confidence": 0.84,
  "low_confidence": false,
  "forecast_variance": 0.032
}
```

Confidence logic:
- Base confidence = `1 - forecast_variance` (from ARIMA residuals)
- Penalize if RMSE (from `evaluate_forecast`) is high
- `low_confidence = True` if `confidence < 0.65` or `forecast_variance > 0.15`

#### [MODIFY] [advanced_ml_model.py](file:///c:/Users/Admin/Downloads/test/archive/backend/services/advanced_ml_model.py)

- **Update** [generate_realistic_training_data()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/advanced_ml_model.py#24-177) — add derived `river_level_estimated` and `soil_saturation` columns to synthetic data so model trains on all 3 variable types
- **Add** `evaluate_flood_prediction(X_test, y_test, y_pred, y_proba)` — returns full evaluation dict:
  ```python
  {
    "accuracy": 0.94, "precision": {...}, "recall": {...}, "f1": {...},
    "confusion_matrix": [[...]], "roc_auc": 0.97
  }
  ```
- **Update** [train_advanced_model()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/advanced_ml_model.py#178-270) — calls `evaluate_flood_prediction` and stores in `self.model_metrics`

---

### Django Integration

#### [MODIFY] [tasks.py](file:///c:/Users/Admin/Downloads/test/archive/backend/prediction/tasks.py)

- Update [generate_forecast_for_location()](file:///c:/Users/Admin/Downloads/test/archive/backend/prediction/tasks.py#95-177) to import and call `predict_flood_risk()` from `prediction_engine` instead of calling [FloodForecastingEngine](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py#14-273) directly
- This simplifies the task to a thin orchestration layer — all ML logic stays in services

---

## Verification Plan

### Automated Tests — Standalone Validation Script

A new validation script `backend/test_multivar_pipeline.py` will be created to test the upgraded pipeline end-to-end without requiring a live Django server or Open-Meteo connection (uses synthetic data):

```bash
# Run from backend directory
cd c:\Users\Admin\Downloads\test\archive\backend
python test_multivar_pipeline.py
```

The script validates:
1. `estimate_river_level()` produces physically plausible values (0.5–15m range)
2. `compute_soil_saturation()` produces values in [0, 1]
3. [forecast_rainfall()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py#66-115), `forecast_river_level()`, `forecast_soil_saturation()` each return 168-row DataFrames
4. `evaluate_forecast()` returns dict with `mae`, `rmse` keys
5. `generate_future_features()` returns a DataFrame with > 50 columns
6. `predict_flood_risk()` returns exactly 7 dicts with keys: `day, rain_mm, river_m, soil_saturation, flood_probability, risk_level, confidence, low_confidence`
7. `evaluate_flood_prediction()` returns dict with `accuracy`, `precision`, `recall`, `f1`, `confusion_matrix`

### Backward Compatibility — Existing Test Suite

The existing API test suite ([backend/tests/test_flood_api.py](file:///c:/Users/Admin/Downloads/test/archive/backend/tests/test_flood_api.py)) exercises the `/api/forecast/7-day/{id}/` endpoint. After the upgrade, it should still pass because the Django task and API response format are maintained.

> [!NOTE]
> The existing API tests require a live running server and network access to Open-Meteo. They are integration tests, not unit tests. The standalone validation script above is the primary automated verification.

### Manual Verification

After running the validation script, verify the output format:
```
Day 1: rain=22.4mm river=5.1m soil=0.78 prob=0.72 level=HIGH conf=0.84
Day 2: ...
Forecast MAE=1.23 RMSE=2.11
Model Accuracy=94.2% F1(HIGH)=0.91
```
