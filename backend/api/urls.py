from django.urls import path
from api.views import (
    LocationListView,
    LocationMapView,
    LocationDetailView,
    CurrentEnvironmentalData,
    AllLocationsCurrentData,
    PredictionHistory,
    EnvironmentalDataTrends,
    SystemStatus,
    HealthCheck
)
from api.advanced_views import (
    SevenDayForecastView,
    HistoricalTrendsView,
    IoTDataUploadView,
    FloodAlertsView,
    RealTimePredictionView,
    TriggerDataFetchView,
    SystemHealthView
)

urlpatterns = [
    # Location endpoints
    path('locations/', LocationListView.as_view(), name='locations-list'),
    path('locations/map/', LocationMapView.as_view(), name='locations-map'),
    path('locations/<int:location_id>/', LocationDetailView.as_view(), name='location-detail'),
    
    # Legacy endpoints (v2.0)
    path('current-data/', CurrentEnvironmentalData.as_view(), name='current-data'),
    path('all-locations-data/', AllLocationsCurrentData.as_view(), name='all-locations-data'),
    path('history/', PredictionHistory.as_view(), name='history'),
    path('trends/', EnvironmentalDataTrends.as_view(), name='trends'),
    path('status/', SystemStatus.as_view(), name='status'),
    path('health/', HealthCheck.as_view(), name='health'),
    
    # Advanced AI/ML endpoints (v3.0)
    path('forecast/7-day/<int:location_id>/', SevenDayForecastView.as_view(), name='forecast-7day'),
    path('trends/raw/<int:location_id>/', HistoricalTrendsView.as_view(), name='historical-trends-raw'),
    path('predictions/real-time/<int:location_id>/', RealTimePredictionView.as_view(), name='real-time-prediction'),
    
    # IoT endpoints
    path('iot/upload/', IoTDataUploadView.as_view(), name='iot-upload'),
    
    # Alerts
    path('alerts/', FloodAlertsView.as_view(), name='alerts'),
    
    # Admin/Maintenance
    path('admin/trigger-fetch/<int:location_id>/', TriggerDataFetchView.as_view(), name='trigger-fetch'),
    path('system/health/', SystemHealthView.as_view(), name='system-health'),
]