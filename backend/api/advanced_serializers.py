from rest_framework import serializers
from prediction.models import (
    Location, WeatherHistorical, WeatherForecast, 
    IoTSensorData, RiverWaterLevel, FloodPrediction,
    FloodForecast, FloodAlert
)

class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = '__all__'

class WeatherHistoricalSerializer(serializers.ModelSerializer):
    location_name = serializers.CharField(source='location.name', read_only=True)
    
    class Meta:
        model = WeatherHistorical
        fields = '__all__'

class WeatherForecastSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeatherForecast
        fields = '__all__'

class IoTSensorDataSerializer(serializers.ModelSerializer):
    class Meta:
        model = IoTSensorData
        fields = '__all__'
        read_only_fields = ['created_at', 'is_validated', 'quality_score']

class RiverWaterLevelSerializer(serializers.ModelSerializer):
    class Meta:
        model = RiverWaterLevel
        fields = '__all__'

class FloodPredictionSerializer(serializers.ModelSerializer):
    location_name = serializers.CharField(source='location.name', read_only=True)
    
    class Meta:
        model = FloodPrediction
        fields = '__all__'

class FloodForecastSerializer(serializers.ModelSerializer):
    location_name = serializers.CharField(source='location.name', read_only=True)
    
    class Meta:
        model = FloodForecast
        fields = '__all__'

class FloodAlertSerializer(serializers.ModelSerializer):
    location_name = serializers.CharField(source='location.name', read_only=True)
    
    class Meta:
        model = FloodAlert
        fields = '__all__'
