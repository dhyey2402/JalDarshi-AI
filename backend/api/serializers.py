from rest_framework import serializers
from prediction.models import Location, EnvironmentalData, PredictionLog

class LocationSerializer(serializers.ModelSerializer):
    """Full location serializer for v2.0/v3.0 compatibility."""
    class Meta:
        model = Location
        fields = '__all__'

class LocationSummarySerializer(serializers.ModelSerializer):
    """Simplified location serializer for map markers in v2.0 dashboard."""
    class Meta:
        model = Location
        fields = ['id', 'name', 'latitude', 'longitude']

class EnvironmentalDataSerializer(serializers.ModelSerializer):
    """Serializer for the legacy EnvironmentalData model."""
    class Meta:
        model = EnvironmentalData
        fields = '__all__'

class PredictionLogSerializer(serializers.ModelSerializer):
    """Serializer for the legacy PredictionLog model, including nested environmental data."""
    environmental_data = EnvironmentalDataSerializer(read_only=True)
    
    class Meta:
        model = PredictionLog
        fields = '__all__'
