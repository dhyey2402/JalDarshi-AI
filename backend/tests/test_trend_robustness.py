import pandas as pd
import numpy as np
import sys
import os

sys.path.append(os.path.join(os.getcwd(), 'backend'))
from services.trend_analyzer import RainfallTrendAnalyzer

def generate_test_data(case_name, n_points=240):
    now = pd.Timestamp.now(tz='UTC')
    times = pd.date_range(end=now, periods=n_points, freq='h')
    if case_name == "increasing":
        rain = np.linspace(0, 10, n_points)
    elif case_name == "decreasing":
        rain = np.linspace(10, 0, n_points)
    elif case_name == "stable_zero":
        rain = np.zeros(n_points)
    elif case_name == "bengaluru_spike":
        rain = np.zeros(n_points)
        rain[-12] = 25.0
    elif case_name == "intermittent_spike_old":
        rain = np.zeros(n_points)
        rain[100] = 30.0 
    elif case_name == "noisy":
        rain = np.random.uniform(0, 50, n_points)
    elif case_name == "short":
        n_points = 24
        times = pd.date_range(end=now, periods=n_points, freq='h')
        rain = np.linspace(0, 5, n_points)
    else:
        rain = np.zeros(n_points)
    return pd.DataFrame({'timestamp': times, 'rainfall_intensity': rain})

def run_tests():
    analyzer = RainfallTrendAnalyzer()
    cases = ["increasing", "decreasing", "stable_zero", "bengaluru_spike", "intermittent_spike_old", "noisy", "short"]
    for case in cases:
        df = generate_test_data(case)
        res = analyzer.detect_trend(df)
        print(f"{case}|{res['trend']}|{res['slope']}|{res['confidence']}|{res['spike_detected']}")

if __name__ == "__main__":
    run_tests()
