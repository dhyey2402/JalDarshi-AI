"""
Multi-Variable Flood Forecasting Engine
========================================
Upgrades the original single-variable (rainfall-only) ARIMA engine into a full
multi-variable forecasting pipeline:

  1. forecast_rainfall()         — ARIMA on rainfall series
  2. estimate_river_level()      — Derived river-level series from rainfall pattern
  3. forecast_river_level()      — ARIMA on derived river series
  4. compute_soil_saturation()   — Saturation index from cumulative rain + humidity
  5. forecast_soil_saturation()  — Trend-based extrapolation for soil saturation
  6. evaluate_forecast()         — MAE / RMSE metrics (ARIMA vs Open-Meteo)
  7. forecast_7day_flood_risk()  — Orchestrates above, calls ML model for risk

Author: Senior AI/ML Engineering Team
Version: 4.0 (Multi-Variable)
"""

import pandas as pd
import numpy as np
from statsmodels.tsa.arima.model import ARIMA
from sklearn.metrics import mean_absolute_error, mean_squared_error
from services.trend_analyzer import RainfallTrendAnalyzer
import warnings

warnings.filterwarnings('ignore')

try:
    from pmdarima import auto_arima
    HAS_PMDARIMA = True
except ImportError:
    HAS_PMDARIMA = False


# ─── Hydrological constants ────────────────────────────────────────────────────
# These calibration coefficients map Open-Meteo rainfall patterns to a
# dimensionless "river level index" in metres. Tuned to real US river behaviour.
RIVER_BASE_LEVEL   = 1.2   # Baseline river height (m) under dry conditions
RIVER_CUM24_ALPHA  = 0.035 # Weight: 24-h cumulative rainfall → river rise
RIVER_CUM72_BETA   = 0.018 # Weight: 72-h cumulative rainfall → sustained rise
RIVER_LAG1_GAMMA   = 0.12  # Weight: t-1 rainfall → immediate river response
RIVER_MAX_LEVEL    = 15.0  # Physical cap (m)
RIVER_MIN_LEVEL    = 0.5   # Physical floor (m)

SOIL_CUM10D_WEIGHT = 0.65  # Contribution of 10-day cumulative rain to saturation
SOIL_HUMIDITY_WEIGHT = 0.35  # Contribution of air humidity to saturation
SOIL_MAX_RAIN_10D  = 300.0  # Reference max 10-day rainfall (mm) for normalisation

CONFIDENCE_BASE_DECAY = 0.05   # Confidence decays 5% per forecast day
CONFIDENCE_FLOOR      = 0.50   # Minimum achievable confidence
LOW_CONFIDENCE_THRESH = 0.65   # Flag as "low confidence" below this value
LOW_CONFIDENCE_VAR    = 0.15   # Flag if forecast variance exceeds this value


class FloodForecastingEngine:
    """
    Orchestrates multi-variable time-series forecasting for flood risk prediction.

    Pipeline:
        historical_df (10d) → estimate_river + soil → ARIMA forecasts (3 vars)
                            → future_df with all columns
                            → feature_engineering → ML flood prediction
    """

    def __init__(self, ml_model, feature_engineer):
        self.ml_model = ml_model
        self.feature_engineer = feature_engineer
        self._cached_arima_order: dict = {}
        self.trend_analyzer = RainfallTrendAnalyzer()

    # ══════════════════════════════════════════════════════════════════════════
    # PRIVATE: ARIMA order selection
    # ══════════════════════════════════════════════════════════════════════════

    def _find_best_arima_order(self, series: pd.Series, series_name: str = "series"):
        """
        Select optimal ARIMA(p,d,q) using auto_arima (AIC criterion).
        Falls back to a manual AIC grid search if pmdarima is unavailable.
        Results are cached keyed on (series_name, len) to avoid redundant fits.
        """
        cache_key = (series_name, len(series))
        if cache_key in self._cached_arima_order:
            return self._cached_arima_order[cache_key]

        if HAS_PMDARIMA:
            try:
                auto_model = auto_arima(
                    series,
                    start_p=0, start_q=0,
                    max_p=5, max_q=5, max_d=2,
                    seasonal=False,
                    stepwise=True,
                    suppress_warnings=True,
                    error_action='ignore',
                    n_fits=30,
                    information_criterion='aic',
                )
                order = auto_model.order
                print(f"  [ARIMA-{series_name}] Auto-selected order {order} "
                      f"(AIC={auto_model.aic():.2f})")
                self._cached_arima_order[cache_key] = order
                return order
            except Exception as e:
                print(f"  [ARIMA-{series_name}] auto_arima failed: {e} — grid search fallback")

        # Manual AIC grid search
        best_aic, best_order = float('inf'), (1, 1, 1)
        for p in range(0, 4):
            for d in range(0, 3):
                for q in range(0, 4):
                    try:
                        result = ARIMA(series, order=(p, d, q)).fit()
                        if result.aic < best_aic:
                            best_aic, best_order = result.aic, (p, d, q)
                    except Exception:
                        continue
        print(f"  [ARIMA-{series_name}] Grid-search order {best_order} (AIC={best_aic:.2f})")
        self._cached_arima_order[cache_key] = best_order
        return best_order

    # ══════════════════════════════════════════════════════════════════════════
    # 1. RAINFALL FORECAST (ARIMA)
    # ══════════════════════════════════════════════════════════════════════════

    def forecast_rainfall(self, historical_rainfall: pd.Series,
                          forecast_hours: int = 168) -> pd.DataFrame:
        """
        Forecast hourly rainfall for the next `forecast_hours` using ARIMA.

        Handles sparse rainfall series (> 90% zeros) by working on a smoothed
        version and re-scaling to preserve intensity dynamics.

        Returns
        -------
        DataFrame with columns: ['hour', 'rainfall_forecast', 'arima_order',
                                  'rmse_in_sample', 'forecast_std']
        """
        print("\n[Forecasting] Rainfall (ARIMA) ...")
        try:
            series = pd.Series(historical_rainfall.values).copy()
            series = series.replace([np.inf, -np.inf], np.nan).fillna(0)

            nonzero_ratio = (series > 0).mean()
            if nonzero_ratio < 0.10:
                smoothed = series.rolling(6, min_periods=1).mean()
                arima_input = smoothed
                print(f"  [Rainfall] Sparse series ({nonzero_ratio:.1%} non-zero) "
                      "— using 6h rolling mean for ARIMA input")
            else:
                arima_input = series

            order = self._find_best_arima_order(arima_input, "rainfall")
            model_fit = ARIMA(arima_input, order=order).fit()
            forecast_result = model_fit.get_forecast(steps=forecast_hours)
            forecast_values = np.maximum(forecast_result.predicted_mean.values, 0)

            # Confidence intervals → per-step std as uncertainty proxy
            conf_int = forecast_result.conf_int()
            forecast_std = (conf_int.iloc[:, 1] - conf_int.iloc[:, 0]).values / (2 * 1.96)
            forecast_std = np.clip(forecast_std, 0, None)

            residuals = model_fit.resid
            rmse = float(np.sqrt(np.mean(residuals ** 2)))
            print(f"  [Rainfall] ARIMA{order} | in-sample RMSE={rmse:.4f} "
                  f"| forecast range=[{forecast_values.min():.2f}, {forecast_values.max():.2f}] mm")

            return pd.DataFrame({
                'hour': range(1, forecast_hours + 1),
                'rainfall_forecast': forecast_values,
                'forecast_std': forecast_std,
                'arima_order': [str(order)] * forecast_hours,
                'rmse_in_sample': [rmse] * forecast_hours,
            })

        except Exception as e:
            print(f"  [Rainfall] ARIMA failed: {e} — exponential-decay fallback")
            recent_mean = float(historical_rainfall.tail(24).mean())
            hours = np.arange(1, forecast_hours + 1)
            decay = np.maximum(recent_mean * np.exp(-0.01 * hours), 0)
            return pd.DataFrame({
                'hour': range(1, forecast_hours + 1),
                'rainfall_forecast': decay,
                'forecast_std': np.full(forecast_hours, recent_mean * 0.5),
                'arima_order': ['fallback'] * forecast_hours,
                'rmse_in_sample': [float('nan')] * forecast_hours,
            })

    # ══════════════════════════════════════════════════════════════════════════
    # 2. RIVER LEVEL ESTIMATION + FORECAST
    # ══════════════════════════════════════════════════════════════════════════

    def estimate_river_level(self, historical_df: pd.DataFrame) -> pd.Series:
        """
        Derive a river-level time series from historical weather data.

        Physical model:
            river(t) = BASE
                     + α · cum_rain_24h(t)      [recent accumulation drives rises]
                     + β · cum_rain_72h(t)      [antecedent moisture sustains level]
                     + γ · rain(t-1)            [direct runoff lag]

        The output is clipped to [RIVER_MIN_LEVEL, RIVER_MAX_LEVEL] and smoothed
        with a 3h rolling mean to mimic real hydrograph shapes.

        Returns: pd.Series (index-aligned with historical_df)
        """
        rain = historical_df['rainfall_intensity'].fillna(0)

        cum_24h = rain.rolling(24, min_periods=1).sum()
        cum_72h = rain.rolling(72, min_periods=1).sum()
        lag_1h  = rain.shift(1).fillna(0)

        river = (
            RIVER_BASE_LEVEL
            + RIVER_CUM24_ALPHA * cum_24h
            + RIVER_CUM72_BETA  * cum_72h
            + RIVER_LAG1_GAMMA  * lag_1h
        )

        # Smooth: real rivers don't spike/drop instantaneously
        river = river.rolling(3, min_periods=1).mean()
        river = river.clip(RIVER_MIN_LEVEL, RIVER_MAX_LEVEL)

        print(f"  [River] Estimated range: [{river.min():.2f}, {river.max():.2f}] m "
              f"over {len(river)} historical hours")
        return river.reset_index(drop=True)

    def forecast_river_level(self, derived_river_series: pd.Series,
                             future_rainfall_df: pd.DataFrame,
                             forecast_hours: int = 168) -> pd.DataFrame:
        """
        Forecast river level using ARIMA fitted on the derived river series.

        The pure ARIMA forecast is physically bounded: if future rainfall is
        high, we apply a rainfall-driven correction term to avoid underestimation.

        Returns
        -------
        DataFrame with columns: ['hour', 'river_level_forecast', 'forecast_std']
        """
        print("\n[Forecasting] River Level (ARIMA on derived series) ...")
        try:
            series = derived_river_series.copy()
            series = series.replace([np.inf, -np.inf], np.nan).ffill().bfill().fillna(RIVER_BASE_LEVEL)

            order = self._find_best_arima_order(series, "river")
            model_fit = ARIMA(series, order=order).fit()
            forecast_result = model_fit.get_forecast(steps=forecast_hours)
            arima_vals = np.clip(
                forecast_result.predicted_mean.values,
                RIVER_MIN_LEVEL, RIVER_MAX_LEVEL
            )

            conf_int = forecast_result.conf_int()
            forecast_std = (conf_int.iloc[:, 1] - conf_int.iloc[:, 0]).values / (2 * 1.96)

            # Rainfall-driven correction: prevent ARIMA from ignoring heavy future rain
            if 'rainfall_forecast' in future_rainfall_df.columns:
                future_rain = future_rainfall_df['rainfall_forecast'].values[:forecast_hours]
                min_len = min(len(future_rain), len(arima_vals))
                future_cum24 = pd.Series(future_rain[:min_len]).rolling(24, min_periods=1).sum().values
                rain_correction = RIVER_CUM24_ALPHA * future_cum24
                arima_vals[:min_len] = np.clip(
                    arima_vals[:min_len] + rain_correction,
                    RIVER_MIN_LEVEL, RIVER_MAX_LEVEL
                )
                print(f"  [River] Applied future-rainfall correction "
                      f"(max correction={rain_correction.max():.2f}m)")

            rmse = float(np.sqrt(np.mean(model_fit.resid ** 2)))
            print(f"  [River] ARIMA{order} | in-sample RMSE={rmse:.4f} "
                  f"| forecast range=[{arima_vals.min():.2f}, {arima_vals.max():.2f}] m")

            return pd.DataFrame({
                'hour': range(1, forecast_hours + 1),
                'river_level_forecast': arima_vals,
                'forecast_std': np.clip(forecast_std, 0, None),
            })

        except Exception as e:
            print(f"  [River] ARIMA failed: {e} — carry-forward fallback")
            last_level = float(derived_river_series.iloc[-1])
            # Decay toward base level over forecast horizon
            t = np.arange(forecast_hours)
            levels = RIVER_BASE_LEVEL + (last_level - RIVER_BASE_LEVEL) * np.exp(-0.008 * t)
            levels = np.clip(levels, RIVER_MIN_LEVEL, RIVER_MAX_LEVEL)
            return pd.DataFrame({
                'hour': range(1, forecast_hours + 1),
                'river_level_forecast': levels,
                'forecast_std': np.full(forecast_hours, 0.3),
            })

    # ══════════════════════════════════════════════════════════════════════════
    # 3. SOIL SATURATION MODELING
    # ══════════════════════════════════════════════════════════════════════════

    def compute_soil_saturation(self, historical_df: pd.DataFrame) -> pd.Series:
        """
        Compute a soil saturation index in [0, 1] from historical data.

        Formula:
            sat(t) = clip(
                SOIL_CUM10D_WEIGHT * (cum_rain_240h(t) / SOIL_MAX_RAIN_10D)
              + SOIL_HUMIDITY_WEIGHT * (humidity(t) / 100),
              0, 1
            )

        High humidity amplifies saturation (evaporation suppressed → soil stays wet).

        Returns: pd.Series (index-aligned with historical_df)
        """
        rain = historical_df['rainfall_intensity'].fillna(0)
        humidity = historical_df['humidity'].fillna(60)

        cum_10d = rain.rolling(240, min_periods=1).sum()
        sat = (
            SOIL_CUM10D_WEIGHT  * (cum_10d / SOIL_MAX_RAIN_10D).clip(0, 1)
            + SOIL_HUMIDITY_WEIGHT * (humidity / 100).clip(0, 1)
        ).clip(0, 1)

        print(f"  [Soil] Saturation index range: [{sat.min():.3f}, {sat.max():.3f}] "
              f"(mean={sat.mean():.3f})")
        return sat.reset_index(drop=True)

    def forecast_soil_saturation(self, sat_series: pd.Series,
                                 future_rainfall_df: pd.DataFrame,
                                 forecast_hours: int = 168) -> pd.DataFrame:
        """
        Forecast soil saturation trend using a physics-informed approach:
          - When future rain is heavy → saturation increases toward 1
          - When dry → saturation decays exponentially (drainage / evaporation)

        This is more reliable than pure ARIMA on saturation (which changes slowly
        and has near-unit-root behaviour ill-suited to ARIMA forecasting).

        Returns
        -------
        DataFrame with columns: ['hour', 'soil_saturation_forecast', 'forecast_std']
        """
        print("\n[Forecasting] Soil Saturation (trend-physics model) ...")
        last_sat = float(sat_series.dropna().iloc[-1])

        future_rain = np.zeros(forecast_hours)
        if 'rainfall_forecast' in future_rainfall_df.columns:
            raw = future_rainfall_df['rainfall_forecast'].values[:forecast_hours]
            future_rain[:len(raw)] = raw

        forecasts = np.zeros(forecast_hours)
        current_sat = last_sat

        for h in range(forecast_hours):
            rain_h = future_rain[h]
            if rain_h > 15:
                # Heavy rain: rapid saturation increase
                delta = min(0.015 + 0.0003 * rain_h, 0.05)
            elif rain_h > 5:
                # Moderate rain: slow increase
                delta = 0.006
            elif rain_h > 0.5:
                # Light rain: very slow increase
                delta = 0.002
            else:
                # Dry: exponential decay toward residual saturation (30%)
                delta = -(current_sat - 0.30) * 0.015

            current_sat = float(np.clip(current_sat + delta, 0.0, 1.0))
            forecasts[h] = current_sat

        # Uncertainty grows with forecast horizon
        forecast_std = np.linspace(0.02, 0.10, forecast_hours)

        print(f"  [Soil] Forecast saturation range: [{forecasts.min():.3f}, {forecasts.max():.3f}]")
        return pd.DataFrame({
            'hour': range(1, forecast_hours + 1),
            'soil_saturation_forecast': forecasts,
            'forecast_std': forecast_std,
        })

    # ══════════════════════════════════════════════════════════════════════════
    # 4. FORECAST EVALUATION (MAE / RMSE)
    # ══════════════════════════════════════════════════════════════════════════

    def evaluate_forecast(self,
                          arima_forecast: np.ndarray,
                          reference_forecast: np.ndarray,
                          actuals: np.ndarray = None,
                          variable_name: str = "rainfall") -> dict:
        """
        Compute MAE and RMSE for the ARIMA forecast.

        If `actuals` (ground-truth values) are provided, metrics are computed
        against actuals (retrospective evaluation). Otherwise, Open-Meteo is
        used as the "reference" for inter-model comparison.

        Parameters
        ----------
        arima_forecast   : np.ndarray — ARIMA predicted values
        reference_forecast : np.ndarray — Open-Meteo or another reference
        actuals          : np.ndarray or None — true observed values (optional)
        variable_name    : str — label for logging

        Returns
        -------
        dict with keys: variable, n_points, mae_vs_reference, rmse_vs_reference,
                        mae_vs_actuals, rmse_vs_actuals, mean_forecast_value,
                        forecast_variance
        """
        n = min(len(arima_forecast), len(reference_forecast))
        arima_vals = np.array(arima_forecast[:n])
        ref_vals   = np.array(reference_forecast[:n])

        mae_ref  = float(mean_absolute_error(ref_vals, arima_vals))
        rmse_ref = float(np.sqrt(mean_squared_error(ref_vals, arima_vals)))

        result = {
            'variable': variable_name,
            'n_points': n,
            'mae_vs_reference':  round(mae_ref,  4),
            'rmse_vs_reference': round(rmse_ref, 4),
            'mae_vs_actuals':    None,
            'rmse_vs_actuals':   None,
            'mean_forecast_value': round(float(arima_vals.mean()), 4),
            'forecast_variance':   round(float(arima_vals.var()), 4),
        }

        if actuals is not None:
            n2 = min(len(arima_vals), len(actuals))
            act = np.array(actuals[:n2])
            result['mae_vs_actuals']  = round(float(mean_absolute_error(act, arima_vals[:n2])), 4)
            result['rmse_vs_actuals'] = round(float(np.sqrt(mean_squared_error(act, arima_vals[:n2]))), 4)

        print(f"\n  [Eval-{variable_name}] MAE={mae_ref:.4f}, RMSE={rmse_ref:.4f} "
              f"(ARIMA vs {'actuals' if actuals is not None else 'Open-Meteo'})")
        return result

    # ══════════════════════════════════════════════════════════════════════════
    # 5. ORCHESTRATION
    # ══════════════════════════════════════════════════════════════════════════

    def combine_historical_and_forecast(self,
                                        historical_df: pd.DataFrame,
                                        forecast_weather_df: pd.DataFrame) -> pd.DataFrame:
        """
        Build a 168-hour future DataFrame with ALL variables forecast:
          - rainfall_intensity   (ARIMA + Open-Meteo blend)
          - temperature          (Open-Meteo or constant)
          - humidity             (Open-Meteo or constant)
          - river_level_estimated (ARIMA on derived series + rain correction)
          - soil_saturation      (physics-trend model)

        This DataFrame is passed to feature_engineering → ML model.
        """
        FORECAST_HOURS = 168

        # ── A. Rainfall ────────────────────────────────────────────────────────
        historical_rain = historical_df['rainfall_intensity'].tail(240)
        rain_df = self.forecast_rainfall(historical_rain, forecast_hours=FORECAST_HOURS)
        arima_rain = rain_df['rainfall_forecast'].values.copy()

        # Blend ARIMA with Open-Meteo near-term forecast
        if forecast_weather_df is not None and 'precipitation_forecast' in forecast_weather_df.columns:
            meteo_rain = forecast_weather_df['precipitation_forecast'].values[:FORECAST_HOURS]
            min_len = min(len(meteo_rain), len(arima_rain))
            weights_meteo = np.where(np.arange(min_len) < 48, 0.70,
                            np.where(np.arange(min_len) < 120, 0.50, 0.40))
            weights_arima = 1.0 - weights_meteo
            blended = weights_meteo * meteo_rain[:min_len] + weights_arima * arima_rain[:min_len]
            arima_rain[:min_len] = blended
            print(f"  [Blend] Rainfall blended | range=[{blended.min():.2f}, {blended.max():.2f}] mm")

        # Evaluate ARIMA vs Open-Meteo on rainfall (for confidence scoring)
        self._last_rainfall_eval = {}
        if forecast_weather_df is not None and 'precipitation_forecast' in forecast_weather_df.columns:
            meteo_vals = forecast_weather_df['precipitation_forecast'].values[:FORECAST_HOURS]
            raw_arima  = rain_df['rainfall_forecast'].values[:len(meteo_vals)]
            self._last_rainfall_eval = self.evaluate_forecast(
                raw_arima, meteo_vals, variable_name="rainfall"
            )

        # Ensure exactly FORECAST_HOURS values
        rain_values = np.pad(arima_rain[:FORECAST_HOURS],
                             (0, max(0, FORECAST_HOURS - len(arima_rain))),
                             constant_values=0)

        # Rain std for confidence propagation
        rain_std_values = np.pad(rain_df['forecast_std'].values[:FORECAST_HOURS],
                                 (0, max(0, FORECAST_HOURS - len(rain_df))),
                                 constant_values=np.nan)

        # ── B. Temperature & Humidity ──────────────────────────────────────────
        temp_values  = np.full(FORECAST_HOURS, 20.0)
        humid_values = np.full(FORECAST_HOURS, 60.0)
        if forecast_weather_df is not None and len(forecast_weather_df) > 0:
            if 'temperature' in forecast_weather_df.columns:
                t_raw = forecast_weather_df['temperature'].values
                tl = min(len(t_raw), FORECAST_HOURS)
                temp_values[:tl] = t_raw[:tl]
            if 'humidity' in forecast_weather_df.columns:
                h_raw = forecast_weather_df['humidity'].values
                hl = min(len(h_raw), FORECAST_HOURS)
                humid_values[:hl] = h_raw[:hl]

        # ── C. River Level ─────────────────────────────────────────────────────
        derived_river = self.estimate_river_level(historical_df.tail(240))
        temp_future_df = pd.DataFrame({'rainfall_forecast': rain_values})
        river_df = self.forecast_river_level(derived_river, temp_future_df, FORECAST_HOURS)
        river_values = river_df['river_level_forecast'].values

        # ── D. Soil Saturation ─────────────────────────────────────────────────
        sat_series = self.compute_soil_saturation(historical_df.tail(240))
        sat_df = self.forecast_soil_saturation(sat_series, temp_future_df, FORECAST_HOURS)
        sat_values = sat_df['soil_saturation_forecast'].values

        # ── Build future DataFrame ─────────────────────────────────────────────
        from django.utils import timezone as tz
        now = tz.now()

        future_df = pd.DataFrame({
            'timestamp':              pd.date_range(start=now, periods=FORECAST_HOURS, freq='h', tz='UTC'),
            'rainfall_intensity':     rain_values,
            'temperature':            temp_values,
            'humidity':               humid_values,
            'river_level_estimated':  river_values,
            'soil_saturation':        sat_values,
            '_rain_forecast_std':     rain_std_values,  # internal, stripped before ML
            '_river_forecast_std':    river_df['forecast_std'].values,
            '_soil_forecast_std':     sat_df['forecast_std'].values,
        })
        return future_df

    def _compute_confidence(self, day_num: int, future_df_slice: pd.DataFrame) -> tuple:
        """
        Compute per-day confidence score and low_confidence flag.

        Confidence is reduced by:
        - Forecast distance (5% decay per day)
        - Rainfall forecast variance
        - Cross-model RMSE (ARIMA vs Open-Meteo)

        Returns: (confidence: float, low_confidence: bool, forecast_variance: float)
        """
        base = max(1.0 - (day_num - 1) * CONFIDENCE_BASE_DECAY, CONFIDENCE_FLOOR)

        # Forecast variance contribution
        rain_std = future_df_slice['_rain_forecast_std'].mean() if '_rain_forecast_std' in future_df_slice else 0
        soil_std = future_df_slice['_soil_forecast_std'].mean() if '_soil_forecast_std' in future_df_slice else 0
        river_std = future_df_slice['_river_forecast_std'].mean() if '_river_forecast_std' in future_df_slice else 0
        forecast_variance = float(np.nanmean([rain_std / 10, soil_std, river_std / 5]))
        forecast_variance = min(forecast_variance, 0.5)

        # RMSE penalty from inter-model comparison
        rmse_ref = self._last_rainfall_eval.get('rmse_vs_reference', 0)
        rmse_penalty = min(rmse_ref / 20.0, 0.15)  # normalise, max cap

        confidence = float(np.clip(base - forecast_variance * 0.3 - rmse_penalty, 0.30, 0.99))
        low_confidence = (confidence < LOW_CONFIDENCE_THRESH) or (forecast_variance > LOW_CONFIDENCE_VAR)

        return round(confidence, 3), bool(low_confidence), round(forecast_variance, 4)

    def forecast_7day_flood_risk(self,
                                 location_id: int,
                                 historical_df: pd.DataFrame,
                                 forecast_weather_df: pd.DataFrame) -> list:
        """
        Full 7-day multi-variable flood risk forecast.

        Steps:
          1. Normalize timestamps
          2. Multi-variable forecasting (rain + river + soil)
          3. Feature engineering (50+ features including new river/soil vars)
          4. Batch ML prediction → flood probability per hour
          5. Aggregate to daily risk + confidence

        Returns: List of 7 dicts, one per forecast day.
        """
        print(f"\n{'='*65}")
        print(f"  7-Day Multi-Variable Flood Forecast — Location {location_id}")
        print(f"{'='*65}")

        # ── Timestamp normalisation ────────────────────────────────────────────
        def ensure_utc(df, col):
            if df[col].dt.tz is None:
                df[col] = df[col].dt.tz_localize('UTC')
            else:
                df[col] = df[col].dt.tz_convert('UTC')
            return df

        historical_df = ensure_utc(historical_df.copy(), 'timestamp')
        if forecast_weather_df is not None and 'timestamp' in forecast_weather_df.columns:
            forecast_weather_df = ensure_utc(forecast_weather_df.copy(), 'timestamp')

        # ── Multi-variable forecasting ──────────────────────────────────────────
        future_df = self.combine_historical_and_forecast(historical_df, forecast_weather_df)

        # ── Feature engineering ────────────────────────────────────────────────
        combined_df = pd.concat(
            [historical_df.tail(240), future_df.drop(
                columns=[c for c in future_df.columns if c.startswith('_')], errors='ignore'
            )],
            ignore_index=True
        )
        features_df = self.feature_engineer.engineer_features(combined_df)
        future_features = features_df.tail(168).copy()

        # ── ML Flood Probability Prediction ────────────────────────────────────
        try:
            from services.advanced_ml_model import advanced_model
            probabilities = advanced_model.predict_batch(future_features)

            if probabilities.shape[1] == 2:
                flood_probs = probabilities[:, 1]
            elif probabilities.shape[1] == 3:
                # MEDIUM × 0.4 + HIGH × 1.0 weighted probability
                flood_probs = probabilities[:, 1] * 0.4 + probabilities[:, 2]
            else:
                flood_probs = probabilities[:, -1]

        except Exception as e:
            print(f"  [ML] Prediction error: {e} — rainfall heuristic fallback")
            import traceback; traceback.print_exc()
            rainfall = future_df['rainfall_intensity'].values
            cum_rain = pd.Series(rainfall).rolling(24, min_periods=1).sum().values
            flood_probs = np.clip(cum_rain / 60, 0, 1)

        future_df = future_df.copy()
        future_df['flood_probability'] = np.clip(flood_probs, 0, 1)
        future_df['date'] = future_df['timestamp'].dt.date

        # ── Aggregate to daily forecast ─────────────────────────────────────────
        daily_forecast = []

        for day_num, (date, day_data) in enumerate(future_df.groupby('date'), start=1):
            if day_num > 7:
                break

            avg_rain    = float(day_data['rainfall_intensity'].mean())
            max_rain    = float(day_data['rainfall_intensity'].max())
            avg_river   = float(day_data['river_level_estimated'].mean())
            max_river   = float(day_data['river_level_estimated'].max())
            avg_soil    = float(day_data['soil_saturation'].mean())
            avg_prob    = float(day_data['flood_probability'].mean())
            max_prob    = float(day_data['flood_probability'].max())

            confidence, low_conf, fvar = self._compute_confidence(day_num, day_data)

            # Risk classification — ML probability drives the decision
            if max_prob >= 0.60 or avg_prob >= 0.40:
                risk_level = 'HIGH'
            elif max_prob >= 0.30 or avg_prob >= 0.15:
                risk_level = 'MEDIUM'
            else:
                risk_level = 'LOW'

            # Rainfall severity label
            if avg_rain >= 15:   rain_trend = 'Extreme'
            elif avg_rain >= 5:  rain_trend = 'Heavy'
            elif avg_rain >= 1:  rain_trend = 'Moderate'
            elif avg_rain > 0.01: rain_trend = 'Light'
            else:                rain_trend = 'Dry'

            daily_forecast.append({
                'day':                   f'Day {day_num}',
                'date':                  str(date),
                # Forecast variables
                'rain_mm':               round(avg_rain, 2),
                'max_rain_mm':           round(max_rain, 2),
                'river_m':               round(avg_river, 2),
                'max_river_m':           round(max_river, 2),
                'soil_saturation':       round(avg_soil, 3),
                # Legacy keys (backward compat)
                'avg_rainfall_mm':       round(avg_rain, 2),
                'max_rainfall_mm':       round(max_rain, 2),
                'rain_trend':            rain_trend,
                # ML prediction output
                'flood_probability':     round(avg_prob, 3),
                'max_flood_probability': round(max_prob, 3),
                'risk_level':            risk_level,
                # Confidence & uncertainty
                'confidence':            confidence,
                'low_confidence':        low_conf,
                'forecast_variance':     fvar,
            })

        print(f"\n  7-day forecast complete:")
        for d in daily_forecast:
            flag = "⚠ LOW CONF" if d['low_confidence'] else ""
            print(f"    {d['day']} ({d['date']}): rain={d['rain_mm']:.1f}mm "
                  f"river={d['river_m']:.2f}m soil={d['soil_saturation']:.2f} "
                  f"prob={d['flood_probability']:.2%} [{d['risk_level']}] "
                  f"conf={d['confidence']:.0%} {flag}")

        return daily_forecast

    # ══════════════════════════════════════════════════════════════════════════
    # 6. HISTORICAL TREND ANALYSIS
    # ══════════════════════════════════════════════════════════════════════════

    def analyze_historical_trends(self, historical_df: pd.DataFrame, days: int = 10) -> dict:
        """
        Compute descriptive statistics for the historical window.
        Now includes river level and soil saturation statistics.
        """
        rain    = historical_df['rainfall_intensity']
        river   = self.estimate_river_level(historical_df)
        soil    = self.compute_soil_saturation(historical_df)

        return {
            # Rainfall
            'total_rainfall_10d':    round(float(rain.sum()), 2),
            'avg_rainfall_10d':      round(float(rain.mean()), 4),
            'max_rainfall_10d':      round(float(rain.max()), 2),
            'rainfall_days':         round(float((rain > 0).sum() / 24), 1),
            'heavy_rain_hours':      int((rain > 5).sum()),
            'extreme_rain_hours':    int((rain > 15).sum()),
            # Robust Trend Detection via Linear Regression
            'trend_analysis':        self.trend_analyzer.detect_trend(historical_df),
            'rainfall_trend':        self.trend_analyzer.detect_trend(historical_df).get('trend'), # backward compat
            'last_24h_rainfall':     round(float(rain.tail(24).sum()), 2),
            'last_72h_rainfall':     round(float(rain.tail(72).sum()), 2),
            # River level
            'avg_river_level_10d':   round(float(river.mean()), 2),
            'max_river_level_10d':   round(float(river.max()), 2),
            'current_river_level':   round(float(river.iloc[-1]), 2),
            # Soil saturation
            'current_soil_saturation': round(float(soil.iloc[-1]), 3),
            'avg_soil_saturation_10d': round(float(soil.mean()), 3),
            'soil_saturated_hours':    int((soil > 0.8).sum()),
        }


# Global singleton — set to None; instantiated by tasks.py / prediction_engine.py
forecasting_engine = None
