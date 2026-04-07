from django.contrib import admin
from prediction.models import EnvironmentalData, PredictionLog, Location

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ['name', 'region', 'country', 'latitude', 'longitude', 'is_active']
    list_filter = ['country', 'region', 'is_active']
    search_fields = ['name', 'region', 'country']
    ordering = ['name']

@admin.register(EnvironmentalData)
class EnvironmentalDataAdmin(admin.ModelAdmin):
    list_display = ['timestamp', 'location', 'rainfall_intensity', 'river_water_level', 'soil_moisture', 'weather_phase', 'data_source']
    list_filter = ['location', 'weather_phase', 'data_source', 'timestamp']
    search_fields = ['location__name']
    ordering = ['-timestamp']

@admin.register(PredictionLog)
class PredictionLogAdmin(admin.ModelAdmin):
    list_display = ['prediction_time', 'environmental_data', 'risk_level', 'risk_probability', 'confidence_score', 'model_version']
    list_filter = ['risk_level', 'model_version', 'prediction_time']
    ordering = ['-prediction_time']