from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from prediction.models import (
    Location, WeatherHistorical, WeatherForecast,
    IoTSensorData, FloodForecast, FloodPrediction, FloodAlert
)
from api.advanced_serializers import (
    LocationSerializer, WeatherHistoricalSerializer,
    IoTSensorDataSerializer, FloodForecastSerializer,
    FloodPredictionSerializer, FloodAlertSerializer
)
from services.real_weather_api import weather_fetcher
from services.feature_engineering import feature_engineer
from services.advanced_ml_model import advanced_model
from services.forecasting_engine import FloodForecastingEngine
import pandas as pd
import numpy as np
from datetime import timedelta


def run_fetch_weather_data(location_id):
    """Run weather data fetch — async via Celery if available, else sync."""
    from prediction.tasks import fetch_weather_data_for_location
    try:
        result = fetch_weather_data_for_location.delay(location_id)
        # Wait for result with timeout (allows async but blocks for API response)
        return result.get(timeout=120)
    except Exception:
        # Fallback to synchronous if Celery/Redis unavailable
        return fetch_weather_data_for_location(location_id)


def run_generate_forecast(location_id):
    """Run forecast generation — async via Celery if available, else sync."""
    from prediction.tasks import generate_forecast_for_location
    try:
        result = generate_forecast_for_location.delay(location_id)
        return result.get(timeout=120)
    except Exception:
        return generate_forecast_for_location(location_id)


class SevenDayForecastView(APIView):
    """
    GET /api/forecast/7-day/<location_id>/
    Returns 7-day flood risk forecast with daily predictions.
    """
    def get(self, request, location_id):
        try:
            location = Location.objects.get(id=location_id, is_active=True)

            latest_forecast = FloodForecast.objects.filter(
                location=location
            ).order_by('-generated_at').first()

            if not latest_forecast:
                # Generate forecast synchronously
                result = run_generate_forecast(location_id)

                latest_forecast = FloodForecast.objects.filter(
                    location=location
                ).order_by('-generated_at').first()

                if not latest_forecast:
                    return Response({
                        'status': 'no_data',
                        'message': f'Could not generate forecast: {result}. Fetch weather data first.',
                    }, status=status.HTTP_404_NOT_FOUND)

            # Refresh if stale (> 6 hours)
            if latest_forecast.generated_at < timezone.now() - timedelta(hours=6):
                run_generate_forecast(location_id)
                latest_forecast = FloodForecast.objects.filter(
                    location=location
                ).order_by('-generated_at').first()

            return Response({
                'location': LocationSerializer(location).data,
                'generated_at': latest_forecast.generated_at,
                'model_version': latest_forecast.model_version,
                'forecast_days': latest_forecast.forecast_data,
                'historical_trend_analysis': latest_forecast.historical_trend_analysis,
                'next_update': latest_forecast.generated_at + timedelta(hours=6)
            }, status=status.HTTP_200_OK)

        except Location.DoesNotExist:
            return Response({'error': 'Location not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class HistoricalTrendsView(APIView):
    """
    GET /api/historical/trends/<location_id>/?days=10
    Returns 10-day historical trend analysis with hourly data.
    """
    def get(self, request, location_id=None):
        try:
            if location_id is None:
                location_id = request.query_params.get('location_id')
                
            if not location_id:
                return Response({'error': 'location_id is required'}, status=status.HTTP_400_BAD_REQUEST)
                
            location = Location.objects.get(id=location_id, is_active=True)
            days = int(request.query_params.get('days', 10))

            historical_records = WeatherHistorical.objects.filter(
                location=location
            ).order_by('-timestamp')[:days * 24]

            if len(historical_records) < 24:
                return Response({
                    'error': 'Insufficient historical data. Trigger a weather data fetch first.',
                    'records_available': len(historical_records)
                }, status=status.HTTP_404_NOT_FOUND)

            df = pd.DataFrame(list(historical_records.values(
                'timestamp', 'temperature', 'humidity', 'precipitation', 'rainfall_intensity'
            )))
            df = df.sort_values('timestamp')

            rainfall = df['rainfall_intensity']

            trend_analysis = {
                'total_rainfall': round(float(rainfall.sum()), 2),
                'avg_rainfall': round(float(rainfall.mean()), 2),
                'max_rainfall': round(float(rainfall.max()), 2),
                'rainfall_days': round(float((rainfall > 0).sum() / 24), 1),
                'heavy_rain_hours': int((rainfall > 50).sum()),
                'extreme_rain_hours': int((rainfall > 100).sum()),
                'rainfall_trend': 'increasing' if rainfall.tail(48).mean() > rainfall.head(48).mean() else 'decreasing',
                'last_24h_rainfall': round(float(rainfall.tail(24).sum()), 2),
                'last_72h_rainfall': round(float(rainfall.tail(72).sum()), 2),
                'period_start': df['timestamp'].min().isoformat(),
                'period_end': df['timestamp'].max().isoformat()
            }

            hourly_data = []
            for _, row in df.iterrows():
                hourly_data.append({
                    'timestamp': row['timestamp'].isoformat(),
                    'rainfall': round(float(row['rainfall_intensity']), 2),
                    'temperature': round(float(row['temperature']), 1),
                    'humidity': round(float(row['humidity']), 1)
                })

            trend_analysis['hourly_data'] = hourly_data

            return Response({
                'location': LocationSerializer(location).data,
                'analysis_period_days': days,
                'total_data_points': len(df),
                'trend_analysis': trend_analysis
            }, status=status.HTTP_200_OK)

        except Location.DoesNotExist:
            return Response({'error': 'Location not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class IoTDataUploadView(APIView):
    """
    POST /api/iot/upload/
    Upload IoT sensor data with validation and noise filtering.
    """
    def post(self, request):
        try:
            data = request.data

            location_id = data.get('location_id')
            location = Location.objects.get(id=location_id, is_active=True)

            sensor_type = data.get('sensor_type')
            value = float(data.get('value'))
            unit = data.get('unit', '')

            validation_rules = {
                'ultrasonic': {'min': 0, 'max': 50, 'unit': 'meters'},
                'soil_moisture': {'min': 0, 'max': 100, 'unit': 'percentage'},
                'rain_gauge': {'min': 0, 'max': 500, 'unit': 'mm'},
            }

            if sensor_type in validation_rules:
                rules = validation_rules[sensor_type]
                if not (rules['min'] <= value <= rules['max']):
                    return Response({
                        'error': f'Value out of range for {sensor_type}',
                        'expected_range': f"{rules['min']}-{rules['max']} {rules['unit']}"
                    }, status=status.HTTP_400_BAD_REQUEST)

            quality_score = 1.0

            recent_readings = IoTSensorData.objects.filter(
                location=location,
                sensor_id=data.get('sensor_id'),
                sensor_type=sensor_type
            ).order_by('-timestamp')[:10]

            if recent_readings.exists():
                recent_values = [r.value for r in recent_readings]
                mean_val = np.mean(recent_values)
                std_val = np.std(recent_values)
                if std_val > 0 and abs(value - mean_val) > 3 * std_val:
                    quality_score = 0.5

            sensor_data = IoTSensorData.objects.create(
                location=location,
                sensor_id=data.get('sensor_id', 'UNKNOWN'),
                sensor_type=sensor_type,
                timestamp=data.get('timestamp', timezone.now()),
                value=value,
                unit=unit,
                quality_score=quality_score,
                is_validated=quality_score >= 0.7,
                metadata=data.get('metadata', {})
            )

            serializer = IoTSensorDataSerializer(sensor_data)

            return Response({
                'status': 'success',
                'message': 'Sensor data uploaded successfully',
                'data': serializer.data,
                'quality_score': quality_score,
                'is_validated': quality_score >= 0.7
            }, status=status.HTTP_201_CREATED)

        except Location.DoesNotExist:
            return Response({'error': 'Invalid location_id'}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({'error': f'Invalid data format: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class FloodAlertsView(APIView):
    """
    GET /api/alerts/?location_id=<id>&is_active=true
    """
    def get(self, request):
        location_id = request.query_params.get('location_id')
        is_active = request.query_params.get('is_active')
        severity = request.query_params.get('severity')

        queryset = FloodAlert.objects.all()

        if location_id:
            queryset = queryset.filter(location_id=location_id)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        if severity:
            queryset = queryset.filter(severity=severity)

        queryset = queryset.order_by('-triggered_at')[:50]
        serializer = FloodAlertSerializer(queryset, many=True)

        return Response({
            'total_alerts': queryset.count(),
            'alerts': serializer.data
        }, status=status.HTTP_200_OK)


class RealTimePredictionView(APIView):
    """
    GET /api/predictions/real-time/<location_id>/
    Get real-time flood risk prediction using latest data.
    """
    def get(self, request, location_id=None):
        try:
            if location_id is None:
                location_id = request.query_params.get('location_id')
                
            if not location_id:
                return Response({'error': 'location_id is required'}, status=status.HTTP_400_BAD_REQUEST)
                
            location = Location.objects.get(id=location_id, is_active=True)

            historical_records = WeatherHistorical.objects.filter(
                location=location
            ).order_by('-timestamp')[:240]

            if len(historical_records) < 48:
                # Auto-fetch weather data if insufficient
                run_fetch_weather_data(location_id)
                historical_records = WeatherHistorical.objects.filter(
                    location=location
                ).order_by('-timestamp')[:240]

                if len(historical_records) < 48:
                    return Response({
                        'status': 'insufficient_data',
                        'message': 'Could not fetch enough weather data for prediction.',
                        'records_available': len(historical_records)
                    }, status=status.HTTP_404_NOT_FOUND)

            df = pd.DataFrame(list(historical_records.values(
                'timestamp', 'temperature', 'humidity', 'precipitation', 'rainfall_intensity'
            )))
            df = df.sort_values('timestamp')

            features_df = feature_engineer.engineer_features(df)
            latest_features = features_df.tail(1)

            if advanced_model.model is None:
                advanced_model.load_model()

            if advanced_model.model is None:
                # Train if no model exists
                advanced_model.train_advanced_model(feature_engineer)

            prediction_result = advanced_model.predict(latest_features)

            flood_prediction = FloodPrediction.objects.create(
                location=location,
                risk_level=prediction_result['risk_level'],
                flood_probability=prediction_result['flood_probability'],
                confidence_score=prediction_result['confidence_score'],
                model_version='v3.0',
                features_used={'top_features': feature_engineer.feature_names[:10]}
            )

            return Response({
                'location': LocationSerializer(location).data,
                'prediction_time': flood_prediction.prediction_time,
                'risk_level': prediction_result['risk_level'],
                'flood_probability': prediction_result['flood_probability'],
                'confidence_score': prediction_result['confidence_score'],
                'probabilities': prediction_result['probabilities'],
                'model_version': 'v3.0',
                'current_conditions': {
                    'rainfall': round(float(df['rainfall_intensity'].iloc[-1]), 2),
                    'temperature': round(float(df['temperature'].iloc[-1]), 1),
                    'humidity': round(float(df['humidity'].iloc[-1]), 1)
                }
            }, status=status.HTTP_200_OK)

        except Location.DoesNotExist:
            return Response({'error': 'Location not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class TriggerDataFetchView(APIView):
    """
    POST /api/admin/trigger-fetch/<location_id>/
    Manually trigger weather data fetch and forecast generation.
    """
    def post(self, request, location_id):
        try:
            location = Location.objects.get(id=location_id, is_active=True)

            fetch_result = run_fetch_weather_data(location_id)
            forecast_result = run_generate_forecast(location_id)

            return Response({
                'status': 'completed',
                'location': location.name,
                'fetch_result': str(fetch_result),
                'forecast_result': str(forecast_result),
                'message': 'Data fetch and forecast generation completed.'
            }, status=status.HTTP_200_OK)

        except Location.DoesNotExist:
            return Response({'error': 'Location not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SystemHealthView(APIView):
    """
    GET /api/system/health/
    """
    def get(self, request):
        try:
            location_count = Location.objects.filter(is_active=True).count()

            recent_weather = WeatherHistorical.objects.filter(
                timestamp__gte=timezone.now() - timedelta(hours=24)
            ).count()

            recent_forecasts = FloodForecast.objects.filter(
                generated_at__gte=timezone.now() - timedelta(hours=12)
            ).count()

            model_loaded = advanced_model.model is not None

            return Response({
                'status': 'healthy',
                'timestamp': timezone.now().isoformat(),
                'version': 'v3.0',
                'components': {
                    'database': 'operational',
                    'ml_model': 'loaded' if model_loaded else 'not_loaded',
                    'weather_api': 'open_meteo',
                    'task_runner': 'synchronous'
                },
                'statistics': {
                    'active_locations': location_count,
                    'recent_weather_records': recent_weather,
                    'recent_forecasts': recent_forecasts
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'status': 'unhealthy',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
