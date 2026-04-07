import requests
import pandas as pd
from datetime import datetime, timedelta

class RealWeatherDataFetcher:
    def __init__(self):
        self.historical_api = 'https://archive-api.open-meteo.com/v1/archive'
        self.forecast_api = 'https://api.open-meteo.com/v1/forecast'
    
    def fetch_historical_data(self, latitude, longitude, days=10):
        end_date = datetime.now().date() - timedelta(days=2)  # Archive API has 2-5 day lag
        start_date = end_date - timedelta(days=days)
        
        hourly_vars = [
            'temperature_2m', 'relative_humidity_2m', 'precipitation', 
            'rain', 'wind_speed_10m', 'pressure_msl'
        ]
        
        params = {
            'latitude': latitude,
            'longitude': longitude,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'hourly': ','.join(hourly_vars),
            'timezone': 'auto'
        }
        
        try:
            response = requests.get(self.historical_api, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            hourly_data = data.get('hourly', {})
            
            df = pd.DataFrame({
                'timestamp': pd.to_datetime(hourly_data['time']),
                'temperature': hourly_data['temperature_2m'],
                'humidity': hourly_data['relative_humidity_2m'],
                'precipitation': hourly_data['precipitation'],
                'rainfall_intensity': hourly_data['rain'],
                'wind_speed': hourly_data['wind_speed_10m'],
                'pressure': hourly_data['pressure_msl']
            })
            
            df = df.ffill().bfill().fillna(0)
            print(f"Fetched {len(df)} hours of historical data from {start_date} to {end_date}")
            return df
        except Exception as e:
            print(f"Error fetching historical data: {e}")
            return None
    
    def fetch_forecast_data(self, latitude, longitude, days=7):
        hourly_vars = [
            'temperature_2m', 'relative_humidity_2m', 'precipitation', 
            'precipitation_probability', 'wind_speed_10m'
        ]
        
        params = {
            'latitude': latitude,
            'longitude': longitude,
            'hourly': ','.join(hourly_vars),
            'forecast_days': days,
            'timezone': 'auto'
        }
        
        try:
            response = requests.get(self.forecast_api, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            hourly_data = data.get('hourly', {})
            
            df = pd.DataFrame({
                'timestamp': pd.to_datetime(hourly_data['time']),
                'temperature': hourly_data['temperature_2m'],
                'humidity': hourly_data['relative_humidity_2m'],
                'precipitation_forecast': hourly_data['precipitation'],
                'precipitation_probability': hourly_data.get('precipitation_probability', [0]*len(hourly_data['time'])),
                'wind_speed': hourly_data['wind_speed_10m']
            })
            
            df = df.ffill().bfill().fillna(0)
            print(f"Fetched {len(df)} hours of forecast data for next {days} days")
            return df
        except Exception as e:
            print(f"Error fetching forecast data: {e}")
            return None

    def fetch_current_weather(self, latitude, longitude):
        """
        Fetch real-time (current) weather data from Open-Meteo API.
        """
        params = {
            'latitude': latitude,
            'longitude': longitude,
            'current': 'temperature_2m,relative_humidity_2m,precipitation,rain',
            'timezone': 'auto'
        }
        
        try:
            response = requests.get(self.forecast_api, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            current = data.get('current', {})
            
            return {
                'rainfall_intensity': float(current.get('precipitation', 0) or current.get('rain', 0)),
                'temperature': float(current.get('temperature_2m', 20)),
                'humidity': float(current.get('relative_humidity_2m', 60)),
                'timestamp': current.get('time'),
                'data_source': 'open_meteo'
            }
        except Exception as e:
            print(f"Error fetching current weather: {e}")
            return None

weather_fetcher = RealWeatherDataFetcher()