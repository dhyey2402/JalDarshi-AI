from django.db import models
from django.utils import timezone
import json

class Location(models.Model):
    """Geographic locations for flood monitoring"""
    name = models.CharField(max_length=100, unique=True)
    region = models.CharField(max_length=100)
    country = models.CharField(max_length=100, default='USA')
    latitude = models.FloatField()
    longitude = models.FloatField()
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
        
    def __str__(self):
        return f"{self.name}, {self.region}"

class WeatherHistorical(models.Model):
    """Store REAL historical weather data from Open-Meteo API"""
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='weather_historical')
    timestamp = models.DateTimeField(db_index=True)
    temperature = models.FloatField(help_text='Temperature in Celsius')
    humidity = models.FloatField(help_text='Relative humidity %')
    precipitation = models.FloatField(help_text='Total precipitation mm')
    rainfall_intensity = models.FloatField(help_text='Rain intensity mm/h')
    wind_speed = models.FloatField(null=True, blank=True)
    pressure = models.FloatField(null=True, blank=True)
    data_source = models.CharField(max_length=50, default='open_meteo')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        unique_together = ['location', 'timestamp']
        indexes = [
            models.Index(fields=['location', '-timestamp']),
            models.Index(fields=['timestamp']),
        ]
        verbose_name_plural = 'Weather Historical Data'
    
    def __str__(self):
        return f"{self.location.name} - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"

class WeatherForecast(models.Model):
    """Store weather forecast data for next 7 days"""
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='weather_forecasts')
    forecast_timestamp = models.DateTimeField(help_text='When forecast is for')
    created_at = models.DateTimeField(auto_now_add=True, help_text='When forecast was generated')
    temperature = models.FloatField()
    humidity = models.FloatField()
    precipitation_forecast = models.FloatField()
    precipitation_probability = models.FloatField(null=True, blank=True)
    wind_speed = models.FloatField(null=True, blank=True)
    data_source = models.CharField(max_length=50, default='open_meteo')
    
    class Meta:
        ordering = ['forecast_timestamp']
        indexes = [
            models.Index(fields=['location', 'forecast_timestamp']),
        ]
    
    def __str__(self):
        return f"{self.location.name} forecast for {self.forecast_timestamp.strftime('%Y-%m-%d')}"

class IoTSensorData(models.Model):
    """Real-time IoT sensor data from ultrasonic, soil moisture, rain sensors"""
    SENSOR_TYPES = [
        ('ultrasonic', 'Ultrasonic Water Level'),
        ('soil_moisture', 'Soil Moisture Sensor'),
        ('rain_gauge', 'Rain Gauge'),
        ('flow_meter', 'Flow Meter'),
    ]
    
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='iot_sensors')
    sensor_id = models.CharField(max_length=100, help_text='Unique sensor identifier')
    sensor_type = models.CharField(max_length=50, choices=SENSOR_TYPES)
    timestamp = models.DateTimeField()
    value = models.FloatField(help_text='Sensor reading value')
    unit = models.CharField(max_length=20, help_text='Unit of measurement')
    quality_score = models.FloatField(default=1.0, help_text='Data quality 0-1')
    is_validated = models.BooleanField(default=False)
    metadata = models.JSONField(null=True, blank=True, help_text='Additional sensor info')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['location', 'sensor_type', '-timestamp']),
            models.Index(fields=['sensor_id', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.sensor_type} - {self.location.name} - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"

class RiverWaterLevel(models.Model):
    """River water level data (IoT or API)"""
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='river_levels')
    timestamp = models.DateTimeField()
    water_level = models.FloatField(help_text='Water level in meters')
    flow_rate = models.FloatField(null=True, blank=True, help_text='Flow rate m³/s')
    data_source = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['location', '-timestamp']),
        ]

class FloodPrediction(models.Model):
    """Real-time flood risk predictions"""
    RISK_LEVELS = [
        ('LOW', 'Low Risk'),
        ('MEDIUM', 'Medium Risk'),
        ('HIGH', 'High Risk'),
    ]
    
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='predictions')
    prediction_time = models.DateTimeField(default=timezone.now)
    risk_level = models.CharField(max_length=10, choices=RISK_LEVELS)
    flood_probability = models.FloatField(help_text='Probability 0-1')
    confidence_score = models.FloatField(help_text='Model confidence 0-1')
    model_version = models.CharField(max_length=50, default='v3.0')
    features_used = models.JSONField(help_text='Top features contributing to prediction')
    
    class Meta:
        ordering = ['-prediction_time']
        indexes = [
            models.Index(fields=['location', '-prediction_time']),
        ]

class FloodForecast(models.Model):
    """7-day flood risk forecasts"""
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='forecasts')
    generated_at = models.DateTimeField(auto_now_add=True)
    forecast_data = models.JSONField(help_text='Array of 7-day daily predictions')
    model_version = models.CharField(max_length=50, default='v3.0')
    historical_trend_analysis = models.JSONField(null=True, blank=True)
    
    class Meta:
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"{self.location.name} - 7-day forecast - {self.generated_at.strftime('%Y-%m-%d %H:%M')}"

class FloodAlert(models.Model):
    """Flood alerts and notifications"""
    ALERT_TYPES = [
        ('immediate', 'Immediate Risk'),
        ('forecast', 'Forecasted Risk'),
        ('trend', 'Trend Alert'),
    ]
    
    SEVERITY = [
        ('info', 'Informational'),
        ('warning', 'Warning'),
        ('critical', 'Critical'),
    ]
    
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='alerts')
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPES)
    severity = models.CharField(max_length=20, choices=SEVERITY)
    message = models.TextField()
    triggered_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(null=True, blank=True)
    
    class Meta:
        ordering = ['-triggered_at']
        indexes = [
            models.Index(fields=['location', 'is_active', '-triggered_at']),
        ]
    
    def __str__(self):
        return f"{self.severity.upper()} - {self.location.name} - {self.message[:50]}"

# Keep legacy EnvironmentalData for backward compatibility but mark as deprecated
class EnvironmentalData(models.Model):
    """DEPRECATED: Use WeatherHistorical instead"""
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='environmental_data', null=True)
    timestamp = models.DateTimeField(default=timezone.now)
    rainfall_intensity = models.FloatField()
    river_water_level = models.FloatField()
    soil_moisture = models.FloatField()
    temperature = models.FloatField(null=True, blank=True)
    humidity = models.FloatField(null=True, blank=True)
    weather_phase = models.CharField(max_length=50, default='dry')
    data_source = models.CharField(max_length=50, default='deprecated')
    
    class Meta:
        ordering = ['-timestamp']

class PredictionLog(models.Model):
    """DEPRECATED: Use FloodPrediction instead"""
    environmental_data = models.ForeignKey(EnvironmentalData, on_delete=models.CASCADE, related_name='predictions')
    prediction_time = models.DateTimeField(default=timezone.now)
    risk_level = models.CharField(max_length=10)
    risk_probability = models.FloatField()
    confidence_score = models.FloatField()
    model_version = models.CharField(max_length=50, default='v2.0')
    
    class Meta:
        ordering = ['-prediction_time']