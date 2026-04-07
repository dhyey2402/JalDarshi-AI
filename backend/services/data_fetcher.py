import os
import requests
from datetime import datetime, timedelta
import random

class WeatherDataFetcher:
    def __init__(self):
        self.api_url = os.environ.get('OPEN_METEO_API_URL', 'https://api.open-meteo.com/v1/forecast')
        self.default_latitude = 40.7128
        self.default_longitude = -74.0060

    def fetch_real_weather_data(self, latitude=None, longitude=None):
        """
        Fetch real weather data from Open-Meteo API.
        """
        lat = latitude or self.default_latitude
        lon = longitude or self.default_longitude

        params = {
            'latitude': lat,
            'longitude': lon,
            'current': 'temperature_2m,relative_humidity_2m,precipitation,rain',
            'hourly': 'precipitation,rain',
            'timezone': 'auto'
        }

        try:
            response = requests.get(self.api_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            current = data.get('current', {})
            hourly = data.get('hourly', {})

            recent_rainfall = 0
            if 'precipitation' in hourly and hourly['precipitation']:
                recent_precip = [p for p in hourly['precipitation'][-24:] if p is not None]
                recent_rainfall = sum(recent_precip) if recent_precip else 0

            rainfall_intensity = current.get('precipitation', 0) or current.get('rain', 0)
            if rainfall_intensity == 0 and recent_rainfall > 0:
                rainfall_intensity = recent_rainfall / 24

            temperature = current.get('temperature_2m', 20)
            humidity = current.get('relative_humidity_2m', 60)

            river_level = self._estimate_river_level(rainfall_intensity, recent_rainfall, humidity)
            soil_moisture = self._estimate_soil_moisture(recent_rainfall, humidity, temperature)
            drainage_capacity = self._estimate_drainage_capacity(recent_rainfall)

            return {
                'rainfall_intensity': round(rainfall_intensity, 2),
                'river_water_level': round(river_level, 2),
                'soil_moisture': round(soil_moisture, 2),
                'drainage_capacity': round(drainage_capacity, 2),
                'temperature': round(temperature, 2),
                'humidity': round(humidity, 2),
                'data_source': 'api',
                'source': 'Open-Meteo API'
            }

        except Exception as e:
            print(f"Error fetching weather data: {e}")
            return self.generate_fallback_data()

    def _estimate_river_level(self, current_rain, recent_total, humidity):
        """
        Estimate river water level based on rainfall patterns.
        """
        base_level = 2.5
        rain_impact = (current_rain * 0.3) + (recent_total * 0.01)
        humidity_impact = (humidity - 50) * 0.02
        seasonal_variation = random.uniform(-0.5, 0.5)

        level = base_level + rain_impact + humidity_impact + seasonal_variation
        return max(0.5, min(15, level))

    def _estimate_soil_moisture(self, recent_rainfall, humidity, temperature):
        """
        Estimate soil moisture based on weather conditions.
        """
        base_moisture = 40
        rain_impact = min(recent_rainfall * 1.5, 40)
        humidity_impact = (humidity - 50) * 0.4
        temp_impact = (25 - temperature) * 0.3

        moisture = base_moisture + rain_impact + humidity_impact + temp_impact
        return max(10, min(100, moisture))

    def _estimate_drainage_capacity(self, recent_rainfall):
        """
        Estimate drainage system capacity (decreases with heavy rain).
        """
        base_capacity = 85
        rain_impact = min(recent_rainfall * 2, 40)
        capacity = base_capacity - rain_impact + random.uniform(-5, 5)
        return max(20, min(100, capacity))

    def generate_fallback_data(self):
        """
        Generate realistic fallback data when API is unavailable.
        """
        rainfall = random.uniform(0, 50)
        river_level = random.uniform(1.5, 8) + (rainfall * 0.1)
        soil_moisture = random.uniform(30, 85) + (rainfall * 0.5)
        drainage = random.uniform(50, 95) - (rainfall * 0.3)

        return {
            'rainfall_intensity': round(rainfall, 2),
            'river_water_level': round(river_level, 2),
            'soil_moisture': round(min(soil_moisture, 100), 2),
            'drainage_capacity': round(max(drainage, 20), 2),
            'temperature': round(random.uniform(15, 30), 2),
            'humidity': round(random.uniform(40, 90), 2),
            'data_source': 'simulation',
            'source': 'Simulated Data'
        }

    def get_current_data(self, latitude=None, longitude=None):
        """
        Get current environmental data (try API first, fallback to simulation).
        """
        return self.fetch_real_weather_data(latitude, longitude)

data_fetcher = WeatherDataFetcher()