from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from datetime import timedelta

from prediction.models import EnvironmentalData, PredictionLog, Location
from api.serializers import (
    EnvironmentalDataSerializer,
    PredictionLogSerializer,
    LocationSerializer,
    LocationSummarySerializer
)
from services.ml_model import model_instance
from services.multi_location_pipeline import multi_location_manager
from services.real_weather_api import weather_fetcher
from services.forecasting_engine import FloodForecastingEngine
from services.feature_engineering import feature_engineer
from prediction.models import WeatherHistorical
import pandas as pd

class LocationListView(APIView):
    """
    GET /api/locations/
    List all active monitoring locations
    """
    def get(self, request):
        locations = Location.objects.filter(is_active=True)
        serializer = LocationSerializer(locations, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class LocationMapView(APIView):
    """
    GET /api/locations/map/
    Get location summaries for map visualization
    """
    def get(self, request):
        locations = Location.objects.filter(is_active=True)
        serializer = LocationSummarySerializer(locations, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class LocationDetailView(APIView):
    """
    GET /api/locations/<id>/
    Get details for a specific location
    """
    def get(self, request, location_id):
        try:
            location = Location.objects.get(id=location_id, is_active=True)
            serializer = LocationSerializer(location)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Location.DoesNotExist:
            return Response({'error': 'Location not found'}, status=status.HTTP_404_NOT_FOUND)

class CurrentEnvironmentalData(APIView):
    """
    GET /api/current-data/?location_id=<id>
    Fetch current environmental data for a specific location
    """
    def get(self, request):
        location_id = request.query_params.get('location_id')
        
        if not location_id:
            return Response(
                {'error': 'location_id parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            location = Location.objects.get(id=location_id, is_active=True)
        except Location.DoesNotExist:
            return Response(
                {'error': 'Location not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # 1. Check for a very recent record (last 30 mins) to act as a cache
        thirty_mins_ago = timezone.now() - timedelta(minutes=30)
        recent_record = WeatherHistorical.objects.filter(
            location=location,
            timestamp__gte=thirty_mins_ago
        ).order_by('-timestamp').first()
        
        if recent_record:
            rainfall_intensity = recent_record.rainfall_intensity
            temp = recent_record.temperature
            humid = recent_record.humidity
            data_source = 'open_meteo_cached'
            weather_phase = 'clear' if rainfall_intensity == 0 else 'rainy'
            
            # Use history to estimate river/soil
            historical_records = WeatherHistorical.objects.filter(
                location=location
            ).order_by('-timestamp')[:120]
            
            # Default simulation values
            river_level = 2.5
            soil_moisture = 40.0
            
            if historical_records.exists():
                h_df = pd.DataFrame(list(historical_records.values(
                    'timestamp', 'temperature', 'humidity', 'precipitation', 'rainfall_intensity'
                )))
                h_df = h_df.sort_values('timestamp')
                engine = FloodForecastingEngine(None, feature_engineer)
                river_series = engine.estimate_river_level(h_df)
                soil_series = engine.compute_soil_saturation(h_df)
                river_level = float(river_series.iloc[-1])
                soil_moisture = float(soil_series.iloc[-1]) * 100
        else:
            # 2. No recent cache, try to fetch live weather data
            live_data = weather_fetcher.fetch_current_weather(location.latitude, location.longitude)
            
            if live_data:
                # Store this fetch in WeatherHistorical so it's cached for next 30 mins
                # and for other views to use.
                WeatherHistorical.objects.update_or_create(
                    location=location,
                    timestamp=timezone.now(),
                    defaults={
                        'temperature': live_data['temperature'],
                        'humidity': live_data['humidity'],
                        'precipitation': live_data['rainfall_intensity'],
                        'rainfall_intensity': live_data['rainfall_intensity'],
                        'data_source': 'open_meteo'
                    }
                )
                
                historical_records = WeatherHistorical.objects.filter(
                    location=location
                ).order_by('-timestamp')[:120]
                
                river_level = 2.5
                soil_moisture = 40.0
                
                if historical_records.exists():
                    h_df = pd.DataFrame(list(historical_records.values(
                        'timestamp', 'temperature', 'humidity', 'precipitation', 'rainfall_intensity'
                    )))
                    h_df = h_df.sort_values('timestamp')
                    engine = FloodForecastingEngine(None, feature_engineer)
                    river_series = engine.estimate_river_level(h_df)
                    soil_series = engine.compute_soil_saturation(h_df)
                    river_level = float(river_series.iloc[-1])
                    soil_moisture = float(soil_series.iloc[-1]) * 100
                    
                rainfall_intensity = live_data['rainfall_intensity']
                temp = live_data['temperature']
                humid = live_data['humidity']
                data_source = 'open_meteo'
                weather_phase = 'clear' if rainfall_intensity == 0 else 'rainy'
            else:
                # 3. Fallback to simulation if API is down
                generated_data = multi_location_manager.generate_data_for_location(location_id)
                location_state = multi_location_manager.get_location_state(location_id)
                
                rainfall_intensity = generated_data['rainfall_intensity']
                river_level = generated_data['river_water_level']
                soil_moisture = generated_data['soil_moisture']
                temp = generated_data.get('temperature', 25)
                humid = generated_data.get('humidity', 60)
                data_source = generated_data['data_source']
                weather_phase = location_state.get('weather_phase', 'unknown')

        # Save to EnvironmentalData (Legacy Record)
        env_data = EnvironmentalData.objects.create(
            location=location,
            rainfall_intensity=rainfall_intensity,
            river_water_level=river_level,
            soil_moisture=soil_moisture,
            temperature=temp,
            humidity=humid,
            weather_phase=weather_phase,
            data_source=data_source
        )

        # Run ML prediction
        prediction_result = model_instance.predict({
            'rainfall_intensity': env_data.rainfall_intensity,
            'river_water_level': env_data.river_water_level,
            'soil_moisture': env_data.soil_moisture
        })

        # Save prediction
        prediction_log = PredictionLog.objects.create(
            environmental_data=env_data,
            risk_level=prediction_result['risk_level'],
            risk_probability=prediction_result['risk_probability'],
            confidence_score=prediction_result['confidence_score'],
            model_version='v2.0'
        )

        response_data = {
            'location': LocationSerializer(location).data,
            'environmental_data': EnvironmentalDataSerializer(env_data).data,
            'prediction': {
                'risk_level': prediction_result['risk_level'],
                'risk_probability': prediction_result['risk_probability'],
                'confidence_score': prediction_result['confidence_score'],
                'probabilities': prediction_result.get('probabilities', {})
            },
            'source': 'Open-Meteo Real-Time API' if data_source == 'open_meteo' else 'Realistic Time-Based Simulation',
            'weather_phase': weather_phase
        }

        return Response(response_data, status=status.HTTP_200_OK)

class AllLocationsCurrentData(APIView):
    """
    GET /api/all-locations-data/
    Get current data for all active locations (for map updates)
    """
    def get(self, request):
        locations = Location.objects.filter(is_active=True)
        location_ids = [loc.id for loc in locations]
        
        results = []
        # Optimization: Fetch latest weather for all locations in one pass (Database as Cache)
        # We use EnvironmentalData if it's very recent, otherwise WeatherHistorical
        # This replaces 20+ blocking API calls with a few fast DB queries.
        
        for location in locations:
            latest_weather = WeatherHistorical.objects.filter(
                location=location
            ).order_by('-timestamp').first()
            
            if latest_weather:
                rainfall_intensity = latest_weather.rainfall_intensity
                # For map summary, we can use simpler approximations for speed
                river_level = 2.5 
                soil_moisture = 40.0
                weather_phase = 'clear' if rainfall_intensity == 0 else 'rainy'
                data_source = latest_weather.data_source + '_database'
            else:
                # No DB records at all? Use simulation as absolute last resort
                generated_data = multi_location_manager.generate_data_for_location(location.id)
                rainfall_intensity = generated_data['rainfall_intensity']
                river_level = generated_data['river_water_level']
                soil_moisture = generated_data['soil_moisture']
                weather_phase = 'unknown'
                data_source = 'simulation'
            
            # Run prediction
            prediction_result = model_instance.predict({
                'rainfall_intensity': rainfall_intensity,
                'river_water_level': river_level,
                'soil_moisture': soil_moisture
            })
            
            results.append({
                'location_id': location.id,
                'location_name': location.name,
                'latitude': location.latitude,
                'longitude': location.longitude,
                'risk_level': prediction_result['risk_level'],
                'rainfall_intensity': rainfall_intensity,
                'river_water_level': river_level,
                'soil_moisture': soil_moisture,
                'weather_phase': weather_phase,
                'confidence': prediction_result['confidence_score'],
                'source': data_source
            })
        
        return Response(results, status=status.HTTP_200_OK)

class PredictionHistory(APIView):
    """
    GET /api/history/?location_id=<id>&limit=50
    Retrieve historical predictions for a location
    """
    def get(self, request):
        location_id = request.query_params.get('location_id')
        limit = int(request.query_params.get('limit', 50))
        
        if location_id:
            predictions = PredictionLog.objects.filter(
                environmental_data__location_id=location_id
            ).select_related('environmental_data')[:limit]
        else:
            predictions = PredictionLog.objects.select_related('environmental_data')[:limit]
        
        serializer = PredictionLogSerializer(predictions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class EnvironmentalDataTrends(APIView):
    """
    GET /api/trends/?location_id=<id>&hours=24
    Get trend data for charts
    """
    def get(self, request):
        location_id = request.query_params.get('location_id')
        hours = int(request.query_params.get('hours', 24))
        
        if not location_id:
            return Response(
                {'error': 'location_id parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        env_data = EnvironmentalData.objects.filter(
            location_id=location_id
        )[:hours]

        rainfall_trend = []
        river_level_trend = []
        soil_moisture_trend = []

        for data in reversed(list(env_data)):
            timestamp_str = data.timestamp.isoformat()
            rainfall_trend.append({
                'timestamp': timestamp_str,
                'value': data.rainfall_intensity
            })
            river_level_trend.append({
                'timestamp': timestamp_str,
                'value': data.river_water_level
            })
            soil_moisture_trend.append({
                'timestamp': timestamp_str,
                'value': data.soil_moisture
            })

        return Response({
            'rainfall_trend': rainfall_trend,
            'river_level_trend': river_level_trend,
            'soil_moisture_trend': soil_moisture_trend
        }, status=status.HTTP_200_OK)

class SystemStatus(APIView):
    """
    GET /api/status/
    Get current system status
    """
    def get(self, request):
        total_locations = Location.objects.filter(is_active=True).count()
        return Response({
            'status': 'operational',
            'service': 'Flood Prediction System',
            'version': '3.0',
            'model_version': 'v2.0',
            'features': ['rainfall_intensity', 'river_water_level', 'soil_moisture'],
            'total_locations': total_locations,
            'multi_location': True,
            'data_source': 'realistic_simulation'
        }, status=status.HTTP_200_OK)

class HealthCheck(APIView):
    """
    GET /api/health/
    Health check endpoint
    """
    def get(self, request):
        return Response({
            'status': 'healthy',
            'service': 'Flood Prediction System',
            'version': '3.0'
        }, status=status.HTTP_200_OK) 