# Flood Prediction System Upgrade: Multi-Variable AI Forecasting

## Phase 1: Multi-Variable Forecasting Engine
- [ ] Upgrade [forecasting_engine.py](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py)
  - [ ] Add [forecast_rainfall()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py#66-115) function (keep existing ARIMA logic, expose as clean function)
  - [ ] Add `estimate_river_level()` - derive river level from cumulative rainfall + lag features
  - [ ] Add `forecast_river_level()` - ARIMA on derived river series
  - [ ] Add `compute_soil_saturation()` - saturation index from cumulative rain + humidity
  - [ ] Add `forecast_soil_saturation()` - trend-based forecast using rainfall forecast
  - [ ] Add `evaluate_forecast()` with MAE/RMSE metrics comparing ARIMA vs Open-Meteo
  - [ ] Refactor [combine_historical_and_forecast()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/forecasting_engine.py#116-165) to produce river + soil columns

## Phase 2: Feature Engineering Upgrade
- [ ] Upgrade [feature_engineering.py](file:///c:/Users/Admin/Downloads/test/archive/backend/services/feature_engineering.py)
  - [ ] Add river level features (current, rolling, lags, trend)
  - [ ] Add soil saturation features (current, rolling mean, saturation threshold)
  - [ ] Add `generate_future_features()` function for forecast-horizon feature vectors
  - [ ] Ensure backward compatibility with existing [engineer_features()](file:///c:/Users/Admin/Downloads/test/archive/backend/services/feature_engineering.py#14-134) signature

## Phase 3: New Prediction Engine
- [ ] Create `services/prediction_engine.py`
  - [ ] Implement `predict_flood_risk()` - wraps advanced_ml_model call
  - [ ] Add confidence scoring based on forecast variance + RMSE
  - [ ] Add "low confidence" flag when uncertainty threshold exceeded
  - [ ] Produce structured output: `{day, rain, river, soil, risk, level, confidence, low_confidence_flag}`

## Phase 4: ML Model Upgrade
- [ ] Upgrade [advanced_ml_model.py](file:///c:/Users/Admin/Downloads/test/archive/backend/services/advanced_ml_model.py)
  - [ ] Add river_level and soil_saturation to training data generation
  - [ ] Compute evaluation metrics at train time
  - [ ] Expose `evaluate_flood_prediction()` with Accuracy, Precision, Recall, F1, Confusion Matrix
  - [ ] Store metrics in `model_metrics` dict

## Phase 5: Update Django Task Integration
- [ ] Update [prediction/tasks.py](file:///c:/Users/Admin/Downloads/test/archive/backend/prediction/tasks.py)
  - [ ] Import and use `prediction_engine` for structured output
  - [ ] Pass river/soil forecasts through pipeline
  - [ ] Update FloodForecast record with new fields

## Phase 6: Verification
- [ ] Run standalone validation script
- [ ] Validate output format matches expected JSON schema
- [ ] Check backward compatibility (existing API tests still pass)
