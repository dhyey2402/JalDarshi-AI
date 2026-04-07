"""
Advanced Feature Engineering — Multi-Variable Edition
=======================================================
Transforms raw time-series data into 70+ ML features covering:
  - Rainfall patterns (rolling stats, lags, spikes, events)
  - Temperature & humidity signals
  - River level dynamics (new — from estimated/forecast river series)
  - Soil saturation regime (new — from saturation index)
  - Cross-variable interaction indices

Also exposes:
  - generate_future_features(future_df) → feature matrix for forecast horizon

Author: Senior AI/ML Engineering Team
Version: 4.0 (Multi-Variable)
"""

import pandas as pd
import numpy as np
from datetime import datetime


class AdvancedFeatureEngineer:
    """
    Transforms raw time-series weather data into advanced ML features.
    Uses 10-day historical data to compute trend indicators.

    Columns expected in input DataFrame:
        timestamp, temperature, humidity, rainfall_intensity
        [optional new]: river_level_estimated, soil_saturation
    """

    def __init__(self):
        self.feature_names: list = []

    # ══════════════════════════════════════════════════════════════════════════
    # PRIMARY INTERFACE
    # ══════════════════════════════════════════════════════════════════════════

    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate 70+ time-series features from historical + forecast data.

        Input : DataFrame with columns [timestamp, temperature, humidity,
                                        rainfall_intensity, (river_level_estimated),
                                        (soil_saturation)]
        Output: DataFrame with all engineered features (no NaN values)
        """
        df = df.copy()
        df = df.sort_values('timestamp').reset_index(drop=True)

        # Coerce all numeric columns
        numeric_cols = [
            'temperature', 'humidity', 'precipitation',
            'rainfall_intensity', 'river_level_estimated', 'soil_saturation',
        ]
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

        features_df = pd.DataFrame(index=df.index)

        self._add_time_features(df, features_df)
        self._add_rainfall_features(df, features_df)
        self._add_temperature_features(df, features_df)
        self._add_humidity_features(df, features_df)
        self._add_river_level_features(df, features_df)
        self._add_soil_saturation_features(df, features_df)
        self._add_combined_features(df, features_df)
        self._add_statistical_features(df, features_df)

        features_df = features_df.fillna(0)
        self.feature_names = features_df.columns.tolist()

        print(f"[FeatureEngineering] {len(self.feature_names)} features from {len(df)} time points "
              f"({'river included' if 'river_level_estimated' in df.columns else 'river excluded'} | "
              f"{'soil included' if 'soil_saturation' in df.columns else 'soil excluded'})")

        return features_df

    def generate_future_features(self, future_df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate feature matrix for the forecast horizon.

        Identical to engineer_features() but named explicitly so that downstream
        code communicates intent.  The future_df must contain at least:
            timestamp, rainfall_intensity, temperature, humidity,
            river_level_estimated, soil_saturation

        Returns a feature DataFrame aligned with training schema (missing
        columns are zero-filled for compatibility).
        """
        features = self.engineer_features(future_df)

        # Align to training schema
        if self.feature_names:
            for col in self.feature_names:
                if col not in features.columns:
                    features[col] = 0.0
            features = features[self.feature_names]

        return features

    # ══════════════════════════════════════════════════════════════════════════
    # PRIVATE: Feature groups
    # ══════════════════════════════════════════════════════════════════════════

    def _add_time_features(self, df: pd.DataFrame, out: pd.DataFrame):
        """Temporal encoding features."""
        out['hour']          = df['timestamp'].dt.hour
        out['day_of_week']   = df['timestamp'].dt.dayofweek
        out['day_of_month']  = df['timestamp'].dt.day
        out['month']         = df['timestamp'].dt.month
        out['is_weekend']    = (df['timestamp'].dt.dayofweek >= 5).astype(int)

        # Cyclic encoding avoids discontinuity at hour-boundary
        out['hour_sin'] = np.sin(2 * np.pi * out['hour'] / 24)
        out['hour_cos'] = np.cos(2 * np.pi * out['hour'] / 24)
        out['month_sin'] = np.sin(2 * np.pi * out['month'] / 12)
        out['month_cos'] = np.cos(2 * np.pi * out['month'] / 12)

    def _add_rainfall_features(self, df: pd.DataFrame, out: pd.DataFrame):
        """Comprehensive rainfall feature set."""
        if 'rainfall_intensity' not in df.columns:
            return

        rain = df['rainfall_intensity']

        out['rainfall_current'] = rain

        # Rolling statistics across multiple windows
        for window in [3, 6, 12, 24, 48, 72, 168]:
            out[f'rainfall_mean_{window}h'] = rain.rolling(window, min_periods=1).mean()
            out[f'rainfall_max_{window}h']  = rain.rolling(window, min_periods=1).max()
            out[f'rainfall_sum_{window}h']  = rain.rolling(window, min_periods=1).sum()
            out[f'rainfall_std_{window}h']  = rain.rolling(window, min_periods=1).std().fillna(0)

        # 10-day cumulative rainfall (key driver)
        out['rainfall_cumulative_10d'] = rain.rolling(240, min_periods=1).sum()

        # Rate of change
        out['rainfall_change_1h'] = rain.diff(1).fillna(0)
        out['rainfall_change_3h'] = rain.diff(3).fillna(0)
        out['rainfall_change_6h'] = rain.diff(6).fillna(0)

        # Lag features (hydrological memory)
        for lag in [1, 2, 3, 6, 12, 24, 48, 72]:
            out[f'rainfall_lag_{lag}h'] = rain.shift(lag).fillna(0)

        # Intensity spikes
        rain_75 = rain.quantile(0.75)
        out['rainfall_spike_indicator'] = (rain > rain_75).astype(int)
        out['rainfall_spike_count_24h'] = out['rainfall_spike_indicator'].rolling(24, min_periods=1).sum()

        # Consecutive rain event duration
        out['rain_event'] = (rain > 0).astype(int)
        out['rain_event_duration'] = (
            out['rain_event']
            .groupby((out['rain_event'] != out['rain_event'].shift()).cumsum())
            .cumsum()
        )

        # Variance & volatility
        out['rainfall_variance_24h'] = rain.rolling(24, min_periods=1).var().fillna(0)
        out['rainfall_variance_72h'] = rain.rolling(72, min_periods=1).var().fillna(0)

        # Percentiles
        out['rainfall_percentile_75_24h'] = rain.rolling(24, min_periods=1).quantile(0.75)
        out['rainfall_percentile_90_24h'] = rain.rolling(24, min_periods=1).quantile(0.90)

    def _add_temperature_features(self, df: pd.DataFrame, out: pd.DataFrame):
        """Temperature features."""
        if 'temperature' not in df.columns:
            return
        temp = df['temperature']
        out['temperature_current']     = temp
        out['temperature_mean_24h']    = temp.rolling(24, min_periods=1).mean()
        out['temperature_mean_72h']    = temp.rolling(72, min_periods=1).mean()
        out['temperature_std_24h']     = temp.rolling(24, min_periods=1).std().fillna(0)
        out['temperature_change_6h']   = temp.diff(6).fillna(0)
        out['temperature_change_24h']  = temp.diff(24).fillna(0)

    def _add_humidity_features(self, df: pd.DataFrame, out: pd.DataFrame):
        """Humidity features — high humidity suppresses evaporation and worsens flooding."""
        if 'humidity' not in df.columns:
            return
        humidity = df['humidity']
        out['humidity_current']          = humidity
        out['humidity_mean_24h']         = humidity.rolling(24, min_periods=1).mean()
        out['humidity_mean_72h']         = humidity.rolling(72, min_periods=1).mean()
        out['humidity_max_24h']          = humidity.rolling(24, min_periods=1).max()
        out['humidity_change_6h']        = humidity.diff(6).fillna(0)
        out['high_humidity_indicator']   = (humidity > 80).astype(int)
        out['high_humidity_hours_24h']   = out['high_humidity_indicator'].rolling(24, min_periods=1).sum()

    def _add_river_level_features(self, df: pd.DataFrame, out: pd.DataFrame):
        """
        River level features — critical for flood modelling.
        Works when 'river_level_estimated' column is present (historical or forecast).
        Falls back to zero-valued features to preserve schema consistency.
        """
        if 'river_level_estimated' in df.columns:
            river = df['river_level_estimated']
        else:
            # Zero-fill to maintain schema for model compatibility
            river = pd.Series(np.zeros(len(df)), index=df.index)

        # Current state
        out['river_level_current']     = river
        out['river_level_mean_24h']    = river.rolling(24, min_periods=1).mean()
        out['river_level_mean_72h']    = river.rolling(72, min_periods=1).mean()
        out['river_level_max_24h']     = river.rolling(24, min_periods=1).max()
        out['river_level_min_24h']     = river.rolling(24, min_periods=1).min()
        out['river_level_std_24h']     = river.rolling(24, min_periods=1).std().fillna(0)

        # Rate of change — rapidly rising river is a strong flood signal
        out['river_level_change_1h']   = river.diff(1).fillna(0)
        out['river_level_change_6h']   = river.diff(6).fillna(0)
        out['river_level_change_24h']  = river.diff(24).fillna(0)

        # Lag features
        for lag in [1, 6, 24]:
            out[f'river_level_lag_{lag}h'] = river.shift(lag).fillna(0)

        # Alert thresholds (hydrologically meaningful)
        out['river_above_action']   = (river > 4.0).astype(int)  # Action stage (~4m)
        out['river_above_flood']    = (river > 6.0).astype(int)  # Flood stage (~6m)
        out['river_above_major']    = (river > 9.0).astype(int)  # Major flood (>9m)
        out['river_flood_hours_24h'] = out['river_above_flood'].rolling(24, min_periods=1).sum()

        # Cumulative river elevation
        out['river_level_cumulative_10d'] = river.rolling(240, min_periods=1).mean()

    def _add_soil_saturation_features(self, df: pd.DataFrame, out: pd.DataFrame):
        """
        Soil saturation features — saturated soil increases surface runoff,
        raising flood risk even under moderate rainfall.
        """
        if 'soil_saturation' in df.columns:
            soil = df['soil_saturation']
        else:
            soil = pd.Series(np.zeros(len(df)), index=df.index)

        out['soil_saturation_current']   = soil
        out['soil_saturation_mean_24h']  = soil.rolling(24, min_periods=1).mean()
        out['soil_saturation_mean_72h']  = soil.rolling(72, min_periods=1).mean()
        out['soil_saturation_max_24h']   = soil.rolling(24, min_periods=1).max()

        # Trend
        out['soil_saturation_change_6h']  = soil.diff(6).fillna(0)
        out['soil_saturation_change_24h'] = soil.diff(24).fillna(0)

        # Threshold flags
        out['soil_high_saturation']      = (soil > 0.70).astype(int)
        out['soil_saturated_flag']        = (soil > 0.85).astype(int)  # Near-capacity
        out['soil_saturated_hours_24h']   = out['soil_saturated_flag'].rolling(24, min_periods=1).sum()

        # Lag
        out['soil_saturation_lag_24h']   = soil.shift(24).fillna(0)

    def _add_combined_features(self, df: pd.DataFrame, out: pd.DataFrame):
        """
        Cross-variable interaction features — capture compound flood drivers.
        These encode domain knowledge: e.g. heavy rain on saturated soil with
        high river levels → extreme flood risk.
        """
        rain = df.get('rainfall_intensity', pd.Series(np.zeros(len(df)), index=df.index))
        humid = df.get('humidity', pd.Series(np.full(len(df), 60.0), index=df.index))
        river = df.get('river_level_estimated', pd.Series(np.zeros(len(df)), index=df.index))
        soil  = df.get('soil_saturation', pd.Series(np.zeros(len(df)), index=df.index))

        rain_norm  = (rain / (rain.max() + 1)).clip(0, 1)
        river_norm = (river / 15.0).clip(0, 1)

        # Original saturation index (backward compat)
        out['saturation_index'] = (rain_norm * 0.6 + (humid / 100) * 0.4).clip(0, 1)
        out['saturation_index_mean_24h'] = out['saturation_index'].rolling(24, min_periods=1).mean()

        # Compound flood risk index (new — combines all 3 variables)
        out['compound_flood_index'] = (
            rain_norm * 0.40
            + river_norm * 0.35
            + soil.clip(0, 1) * 0.25
        ).clip(0, 1)
        out['compound_flood_index_mean_24h'] = out['compound_flood_index'].rolling(24, min_periods=1).mean()

        # Rain × River interaction (both high = critical)
        out['rain_river_interaction'] = (rain_norm * river_norm).clip(0, 1)

        # Soil × Rain interaction (saturated soil + rain = no absorption)
        out['soil_rain_interaction'] = (soil.clip(0, 1) * rain_norm).clip(0, 1)

        # Triple compound: all three high simultaneously
        out['triple_compound'] = (rain_norm * river_norm * soil.clip(0, 1)).clip(0, 1)

    def _add_statistical_features(self, df: pd.DataFrame, out: pd.DataFrame):
        """Additional statistical features on rainfall (variance, percentiles)."""
        if 'rainfall_intensity' not in df.columns:
            return
        rain = df['rainfall_intensity']
        out['rainfall_variance_24h'] = rain.rolling(24, min_periods=1).var().fillna(0)
        out['rainfall_variance_72h'] = rain.rolling(72, min_periods=1).var().fillna(0)
        out['rainfall_percentile_75_24h'] = rain.rolling(24, min_periods=1).quantile(0.75)
        out['rainfall_percentile_90_24h'] = rain.rolling(24, min_periods=1).quantile(0.90)

    # ══════════════════════════════════════════════════════════════════════════
    # UTILITIES
    # ══════════════════════════════════════════════════════════════════════════

    def get_latest_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Return features for the most recent time point (real-time prediction)."""
        features_df = self.engineer_features(df)
        return features_df.iloc[-1:].copy()

    def get_feature_importance_report(self, model, top_n: int = 20) -> pd.DataFrame | None:
        """Generate feature importance report from trained model."""
        if hasattr(model, 'feature_importances_'):
            importances = model.feature_importances_
            return (
                pd.DataFrame({
                    'feature': self.feature_names[:len(importances)],
                    'importance': importances
                })
                .sort_values('importance', ascending=False)
                .head(top_n)
                .reset_index(drop=True)
            )
        return None


# Global instance
feature_engineer = AdvancedFeatureEngineer()
