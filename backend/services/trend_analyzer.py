import pandas as pd
import numpy as np
from typing import Dict, Union, Optional

class RainfallTrendAnalyzer:
    """
    Robust rainfall trend detection using linear regression and spike detection.
    
    Upgrades naive comparison to a slope-based model with:
    - Proper time indexing (numeric conversion)
    - Smoothing (rolling mean)
    - Meteorologically meaningful spike detection
    - Scientific confidence scores (Slope + R2)
    """

    def __init__(self, trend_threshold: float = 0.005, spike_threshold_abs: float = 5.0):
        """
        Args:
            trend_threshold: Slope threshold for "increasing"/"decreasing" (mm/hr per hour).
            spike_threshold_abs: Absolute threshold (mm/hr) to consider a value a spike.
        """
        self.trend_threshold = trend_threshold
        self.spike_threshold_abs = spike_threshold_abs

    def detect_trend(self, df: pd.DataFrame, column: str = 'rainfall_intensity') -> Dict[str, Union[str, float, bool]]:
        """
        Compute trend using linear regression and detect sudden spikes.
        
        Expected columns: [timestamp, rainfall_intensity]
        """
        # --- 1. Handle Edge Cases: Missing Data & Constant Zero ---
        if df is None or len(df) < 4:
            return {
                "trend": "stable",
                "slope": 0.0,
                "confidence": "low",
                "spike_detected": False,
                "message": "insufficient data points"
            }

        # Handle nulls
        data = df.sort_values('timestamp').copy()
        data[column] = data[column].fillna(0)
        
        # Check for all zeros
        if (data[column] == 0).all():
            return {
                "trend": "stable",
                "slope": 0.0,
                "confidence": "high",
                "spike_detected": False
            }

        # --- 2. Smoothing ---
        # 6-hour rolling mean to remove noise before regression
        rolling_series = data[column].rolling(window=6, min_periods=1).mean()
        
        # --- 3. Time Indexing ---
        # Convert timestamps to numeric scale in hours from start
        time_seconds = (data['timestamp'] - data['timestamp'].min()).dt.total_seconds()
        time_hours = time_seconds / 3600.0
        
        # --- 4. Linear Regression ---
        x = time_hours.values
        y = rolling_series.values
        
        # Fit line: y = mx + c
        try:
            slope, intercept = np.polyfit(x, y, 1)
            # Calculate R2 (coefficient of determination)
            y_pred = slope * x + intercept
            residuals = y - y_pred
            ss_res = np.sum(residuals**2)
            ss_tot = np.sum((y - np.mean(y))**2)
            r2 = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
        except Exception as e:
            return {
                "trend": "stable",
                "slope": 0.0,
                "confidence": "low",
                "spike_detected": False,
                "message": f"Regression failed: {str(e)}"
            }

        # --- 5. Spike Detection ---
        # Logic: value > (mean + 2*std) AND value > absolute_threshold
        mean_val = data[column].mean()
        std_val = data[column].std()
        
        # We check for spikes in the raw data (unsmoothed) for better sensitivity to events
        spike_mask = (data[column] > (mean_val + 2 * std_val)) & (data[column] > self.spike_threshold_abs)
        
        # Look for spikes in the last 48 hours
        last_48h_cutoff = data['timestamp'].max() - pd.Timedelta(hours=48)
        recent_spikes = data[spike_mask & (data['timestamp'] >= last_48h_cutoff)]
        spike_detected = not recent_spikes.empty

        # --- 6. Trend Classification ---
        if spike_detected:
            trend = "sudden increase (event)"
        elif slope > self.trend_threshold:
            trend = "increasing"
        elif slope < -self.trend_threshold:
            trend = "decreasing"
        else:
            trend = "stable"

        # Special Case: Intermittent rainfall (0 -> spike -> 0)
        # If trend was "increasing" but current value is near zero, downgrade to stable or sudden increase if spike seen
        if trend == "increasing" and data[column].tail(6).mean() < 0.1:
            trend = "sudden increase (event)" if spike_detected else "stable"

        # --- 7. Confidence Logic ---
        # High: Strong slope + consistent pattern (high R2)
        # Medium: Moderate slope
        # Low: Noisy (low R2 relative to slope) or near-zero slope or short dataset
        
        if len(df) < 48:
            confidence = "low"
        elif std_val > 10.0:  # Highly noisy data
            confidence = "low"
        elif abs(slope) > (self.trend_threshold * 5) and r2 > 0.7:
            confidence = "high"
        elif abs(slope) > (self.trend_threshold * 2) or r2 > 0.4:
            confidence = "medium"
        else:
            confidence = "low"

        return {
            "trend": trend,
            "slope": round(float(slope), 6),
            "r2": round(float(r2), 4),
            "confidence": confidence,
            "spike_detected": spike_detected
        }
