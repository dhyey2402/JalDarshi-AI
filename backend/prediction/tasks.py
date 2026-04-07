"""
Weather data fetching and forecast generation tasks.
Decorated with @shared_task for Celery async execution.
Can also be called directly as plain functions.
"""
from celery import shared_task
from django.utils import timezone
from prediction.models import (
    Location, WeatherHistorical, WeatherForecast,
    FloodForecast, FloodPrediction, FloodAlert
)
from services.real_weather_api import weather_fetcher
from services.feature_engineering import feature_engineer
from services.advanced_ml_model import advanced_model
from services.prediction_engine import predict_flood_risk
from services.forecasting_engine import FloodForecastingEngine
import pandas as pd


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def fetch_weather_data_for_location(self, location_id):
    """Fetch historical + forecast weather data for a single location from Open-Meteo."""
    try:
        location = Location.objects.get(id=location_id, is_active=True)
        print(f"\n=== Fetching weather data for {location.name} ({location.latitude}, {location.longitude}) ===")

        # Fetch 10-day historical data
        historical_df = weather_fetcher.fetch_historical_data(
            location.latitude, location.longitude, days=10
        )

        if historical_df is not None and len(historical_df) > 0:
            stored = 0
            for _, row in historical_df.iterrows():
                _, created = WeatherHistorical.objects.update_or_create(
                    location=location,
                    timestamp=row['timestamp'],
                    defaults={
                        'temperature': float(row['temperature']),
                        'humidity': float(row['humidity']),
                        'precipitation': float(row['precipitation']),
                        'rainfall_intensity': float(row['rainfall_intensity']),
                        'wind_speed': float(row.get('wind_speed', 0)),
                        'pressure': float(row.get('pressure', 0)),
                        'data_source': 'open_meteo',
                    }
                )
                if created:
                    stored += 1
            print(f"Stored {stored} new historical weather records (total rows: {len(historical_df)})")

        # Fetch 7-day forecast
        forecast_df = weather_fetcher.fetch_forecast_data(
            location.latitude, location.longitude, days=7
        )

        if forecast_df is not None and len(forecast_df) > 0:
            WeatherForecast.objects.filter(location=location).delete()
            forecast_objects = []
            for _, row in forecast_df.iterrows():
                forecast_objects.append(WeatherForecast(
                    location=location,
                    forecast_timestamp=row['timestamp'],
                    temperature=float(row['temperature']),
                    humidity=float(row['humidity']),
                    precipitation_forecast=float(row['precipitation_forecast']),
                    precipitation_probability=float(row.get('precipitation_probability', 0)),
                    wind_speed=float(row.get('wind_speed', 0)),
                    data_source='open_meteo',
                ))
            WeatherForecast.objects.bulk_create(forecast_objects)
            print(f"Stored {len(forecast_objects)} forecast records")

        return f"Success: {location.name}"

    except Location.DoesNotExist:
        return f"Error: Location {location_id} not found"
    except Exception as e:
        print(f"Error fetching weather for location {location_id}: {e}")
        import traceback
        traceback.print_exc()
        return f"Error: {str(e)}"


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def fetch_all_locations_weather_data(self):
    """Fetch weather data for all active locations."""
    locations = Location.objects.filter(is_active=True)
    results = []
    for location in locations:
        result = fetch_weather_data_for_location(location.id)
        results.append(result)
    return {"total_locations": len(locations), "results": results}


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def generate_forecast_for_location(self, location_id):
    """Generate 7-day flood risk forecast for a location."""
    try:
        location = Location.objects.get(id=location_id, is_active=True)
        print(f"\n=== Generating 7-day forecast for {location.name} ===")

        historical_records = WeatherHistorical.objects.filter(
            location=location
        ).order_by('timestamp')

        record_count = historical_records.count()
        if record_count < 48:
            print(f"Insufficient historical data ({record_count} records, need 48+)")
            return f"Insufficient data for {location.name} ({record_count} records)"

        historical_records = historical_records.order_by('-timestamp')[:240]

        historical_df = pd.DataFrame(list(historical_records.values(
            'timestamp', 'temperature', 'humidity', 'precipitation', 'rainfall_intensity'
        )))
        historical_df = historical_df.sort_values('timestamp').reset_index(drop=True)

        forecast_records = WeatherForecast.objects.filter(
            location=location
        ).order_by('forecast_timestamp')[:168]

        forecast_df = None
        if forecast_records.exists():
            forecast_df = pd.DataFrame(list(forecast_records.values(
                'forecast_timestamp', 'temperature', 'humidity', 'precipitation_forecast'
            )))
            forecast_df.rename(columns={'forecast_timestamp': 'timestamp'}, inplace=True)

        # Ensure model is loaded / trained
        if advanced_model.model is None:
            advanced_model.load_model()
        if advanced_model.model is None:
            advanced_model.train_advanced_model(feature_engineer)

        # Use the prediction_engine orchestration layer
        # This runs full multi-variable pipeline: rain + river + soil → ML → risk
        daily_forecast = predict_flood_risk(
            location_id=location.id,
            historical_df=historical_df,
            forecast_weather_df=forecast_df,
        )

        # Historical trend analysis (enhanced with river + soil stats)
        forecasting_engine = FloodForecastingEngine(advanced_model.model, feature_engineer)
        trend_analysis = forecasting_engine.analyze_historical_trends(historical_df)

        # Convert numpy types for JSON serialization
        import numpy as np

        def clean_for_json(obj):
            if isinstance(obj, dict):
                return {k: clean_for_json(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [clean_for_json(v) for v in obj]
            elif isinstance(obj, (np.integer,)):
                return int(obj)
            elif isinstance(obj, (np.floating,)):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            return obj

        daily_forecast = clean_for_json(daily_forecast)
        trend_analysis = clean_for_json(trend_analysis)

        FloodForecast.objects.create(
            location=location,
            forecast_data=daily_forecast,
            historical_trend_analysis=trend_analysis,
            model_version='v4.0',
        )

        print(f"7-day forecast generated and stored for {location.name}")
        return f"Success: {location.name} - {len(daily_forecast)} days forecasted"

    except Location.DoesNotExist:
        return f"Error: Location {location_id} not found"
    except Exception as e:
        print(f"Error generating forecast for location {location_id}: {e}")
        import traceback
        traceback.print_exc()
        return f"Error: {str(e)}"


@shared_task
def generate_all_locations_forecasts():
    """Generate forecasts for all active locations."""
    locations = Location.objects.filter(is_active=True)
    results = []
    for location in locations:
        result = generate_forecast_for_location(location.id)
        results.append(result)
    return {"total_locations": len(locations), "results": results}


@shared_task
def check_and_generate_alerts():
    """Check current conditions and forecasts to generate flood alerts."""
    locations = Location.objects.filter(is_active=True)
    alerts_generated = 0

    for location in locations:
        try:
            latest_forecast = FloodForecast.objects.filter(
                location=location
            ).order_by('-generated_at').first()

            if not latest_forecast:
                continue

            forecast_data = latest_forecast.forecast_data
            high_risk_days = [d for d in forecast_data[:3] if d.get('risk_level') == 'HIGH']

            if high_risk_days:
                existing_alert = FloodAlert.objects.filter(
                    location=location, alert_type='forecast', is_active=True
                ).first()

                if not existing_alert:
                    peak_prob = max(d.get('flood_probability', 0) for d in high_risk_days)
                    message = (
                        f"HIGH flood risk forecasted for {location.name} "
                        f"in next {len(high_risk_days)} days. "
                        f"Peak probability: {peak_prob:.1%}"
                    )

                    FloodAlert.objects.create(
                        location=location,
                        alert_type='forecast',
                        severity='critical' if len(high_risk_days) > 1 else 'warning',
                        message=message,
                        metadata={'forecast_days': high_risk_days},
                    )
                    alerts_generated += 1

        except Exception as e:
            print(f"Error checking alerts for {location.name}: {e}")

    return {"alerts_generated": alerts_generated}


@shared_task
def periodic_weather_fetch():
    """Periodic task: fetch weather data for all locations (hourly)."""
    print("=== Periodic weather data fetch started ===")
    return fetch_all_locations_weather_data()


@shared_task
def periodic_forecast_generation():
    """Periodic task: generate forecasts for all locations (every 6 hours)."""
    print("=== Periodic forecast generation started ===")
    result = generate_all_locations_forecasts()
    # Also check for alerts after forecasting
    check_and_generate_alerts()
    return result
