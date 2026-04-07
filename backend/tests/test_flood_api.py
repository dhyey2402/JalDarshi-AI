"""
Flood Prediction API Backend Tests
Tests all API endpoints for the flood prediction system including:
- Location endpoints
- Environmental data endpoints
- 7-day forecast endpoints
- Historical trends endpoints
- IoT data upload
- Alerts endpoints
- System health endpoints
"""
import pytest
import requests
import os
import json

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthEndpoints:
    """Health check endpoint tests"""
    
    def test_basic_health_check(self):
        """GET /api/health/ - basic health check"""
        response = requests.get(f"{BASE_URL}/api/health/")
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert data['service'] == 'Flood Prediction System'
        assert data['version'] == '3.0'
        print(f"✓ Health check passed: {data}")
    
    def test_system_health_check(self):
        """GET /api/system/health/ - detailed system health"""
        response = requests.get(f"{BASE_URL}/api/system/health/")
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert 'components' in data
        assert 'statistics' in data
        assert data['components']['database'] == 'operational'
        assert data['components']['weather_api'] == 'open_meteo'
        print(f"✓ System health check passed: {data['components']}")


class TestLocationEndpoints:
    """Location API endpoint tests"""
    
    def test_get_all_locations(self):
        """GET /api/locations/ - returns 8 active monitoring locations"""
        response = requests.get(f"{BASE_URL}/api/locations/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 8, f"Expected 8 locations, got {len(data)}"
        
        # Verify location structure
        for loc in data:
            assert 'id' in loc
            assert 'name' in loc
            assert 'region' in loc
            assert 'latitude' in loc
            assert 'longitude' in loc
            assert 'is_active' in loc
            assert loc['is_active'] == True
        
        location_names = [loc['name'] for loc in data]
        assert 'New Orleans' in location_names
        print(f"✓ Got {len(data)} locations: {location_names}")
    
    def test_get_all_locations_data(self):
        """GET /api/all-locations-data/ - returns current data for all locations with risk levels"""
        response = requests.get(f"{BASE_URL}/api/all-locations-data/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 8, f"Expected 8 locations data, got {len(data)}"
        
        # Verify data structure
        for loc_data in data:
            assert 'location_id' in loc_data
            assert 'location_name' in loc_data
            assert 'risk_level' in loc_data
            assert loc_data['risk_level'] in ['LOW', 'MEDIUM', 'HIGH']
            assert 'rainfall_intensity' in loc_data
            assert 'river_water_level' in loc_data
            assert 'soil_moisture' in loc_data
            assert 'confidence' in loc_data
        
        print(f"✓ Got data for {len(data)} locations with risk levels")
    
    def test_get_current_data_for_location(self):
        """GET /api/current-data/?location_id=1 - returns environmental data and ML prediction for New Orleans"""
        response = requests.get(f"{BASE_URL}/api/current-data/", params={'location_id': 1})
        assert response.status_code == 200
        data = response.json()
        
        # Verify location data
        assert 'location' in data
        assert data['location']['name'] == 'New Orleans'
        
        # Verify environmental data
        assert 'environmental_data' in data
        env_data = data['environmental_data']
        assert 'rainfall_intensity' in env_data
        assert 'river_water_level' in env_data
        assert 'soil_moisture' in env_data
        
        # Verify prediction
        assert 'prediction' in data
        pred = data['prediction']
        assert 'risk_level' in pred
        assert pred['risk_level'] in ['LOW', 'MEDIUM', 'HIGH']
        assert 'risk_probability' in pred
        assert 'confidence_score' in pred
        
        print(f"✓ Current data for New Orleans: risk={pred['risk_level']}, prob={pred['risk_probability']:.2f}")
    
    def test_get_current_data_missing_location_id(self):
        """GET /api/current-data/ without location_id should return 400"""
        response = requests.get(f"{BASE_URL}/api/current-data/")
        assert response.status_code == 400
        data = response.json()
        assert 'error' in data
        print(f"✓ Missing location_id returns 400: {data['error']}")
    
    def test_get_current_data_invalid_location(self):
        """GET /api/current-data/?location_id=999 should return 404"""
        response = requests.get(f"{BASE_URL}/api/current-data/", params={'location_id': 999})
        assert response.status_code == 404
        data = response.json()
        assert 'error' in data
        print(f"✓ Invalid location returns 404: {data['error']}")


class TestForecastEndpoints:
    """7-day forecast endpoint tests"""
    
    def test_get_7day_forecast(self):
        """GET /api/forecast/7-day/1/ - returns 7-day flood risk forecast with daily predictions"""
        response = requests.get(f"{BASE_URL}/api/forecast/7-day/1/")
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert 'location' in data
        assert data['location']['name'] == 'New Orleans'
        assert 'generated_at' in data
        assert 'model_version' in data
        assert 'forecast_days' in data
        
        # Verify 7 days of forecast
        forecast_days = data['forecast_days']
        assert isinstance(forecast_days, list)
        assert len(forecast_days) == 7, f"Expected 7 days, got {len(forecast_days)}"
        
        # Verify each day's structure
        for day in forecast_days:
            assert 'day' in day
            assert 'date' in day
            assert 'risk_level' in day
            assert day['risk_level'] in ['LOW', 'MEDIUM', 'HIGH']
            assert 'flood_probability' in day
            assert 0 <= day['flood_probability'] <= 1
        
        print(f"✓ 7-day forecast: {[d['risk_level'] for d in forecast_days]}")
    
    def test_get_7day_forecast_invalid_location(self):
        """GET /api/forecast/7-day/999/ should return 404"""
        response = requests.get(f"{BASE_URL}/api/forecast/7-day/999/")
        assert response.status_code == 404
        data = response.json()
        assert 'error' in data
        print(f"✓ Invalid location forecast returns 404")


class TestHistoricalTrendsEndpoints:
    """Historical trends endpoint tests"""
    
    def test_get_historical_trends(self):
        """GET /api/historical/trends/1/?days=10 - returns 10-day historical weather trends"""
        response = requests.get(f"{BASE_URL}/api/historical/trends/1/", params={'days': 10})
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert 'location' in data
        assert data['location']['name'] == 'New Orleans'
        assert 'analysis_period_days' in data
        assert 'total_data_points' in data
        assert 'trend_analysis' in data
        
        # Verify trend analysis
        analysis = data['trend_analysis']
        assert 'total_rainfall' in analysis
        assert 'avg_rainfall' in analysis
        assert 'max_rainfall' in analysis
        assert 'rainfall_trend' in analysis
        assert analysis['rainfall_trend'] in ['increasing', 'decreasing']
        assert 'hourly_data' in analysis
        
        # Verify hourly data
        hourly = analysis['hourly_data']
        assert isinstance(hourly, list)
        assert len(hourly) > 0
        
        for point in hourly[:5]:  # Check first 5 points
            assert 'timestamp' in point
            assert 'rainfall' in point
            assert 'temperature' in point
            assert 'humidity' in point
        
        print(f"✓ Historical trends: {len(hourly)} data points, trend={analysis['rainfall_trend']}")
    
    def test_get_historical_trends_invalid_location(self):
        """GET /api/historical/trends/999/ should return 404"""
        response = requests.get(f"{BASE_URL}/api/historical/trends/999/")
        assert response.status_code == 404
        data = response.json()
        assert 'error' in data
        print(f"✓ Invalid location historical trends returns 404")


class TestIoTEndpoints:
    """IoT sensor data upload endpoint tests"""
    
    def test_upload_iot_data_ultrasonic(self):
        """POST /api/iot/upload/ - IoT sensor data upload with validation (ultrasonic)"""
        payload = {
            "location_id": 1,
            "sensor_id": "TEST_ULTRASONIC_001",
            "sensor_type": "ultrasonic",
            "value": 3.5,
            "unit": "meters"
        }
        response = requests.post(f"{BASE_URL}/api/iot/upload/", json=payload)
        assert response.status_code == 201
        data = response.json()
        
        assert data['status'] == 'success'
        assert 'data' in data
        assert data['data']['sensor_type'] == 'ultrasonic'
        assert data['data']['value'] == 3.5
        assert 'quality_score' in data
        assert 'is_validated' in data
        
        print(f"✓ IoT ultrasonic upload: quality={data['quality_score']}, validated={data['is_validated']}")
    
    def test_upload_iot_data_soil_moisture(self):
        """POST /api/iot/upload/ - IoT soil moisture sensor upload"""
        payload = {
            "location_id": 1,
            "sensor_id": "TEST_SOIL_001",
            "sensor_type": "soil_moisture",
            "value": 65.0,
            "unit": "percentage"
        }
        response = requests.post(f"{BASE_URL}/api/iot/upload/", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data['status'] == 'success'
        print(f"✓ IoT soil moisture upload successful")
    
    def test_upload_iot_data_rain_gauge(self):
        """POST /api/iot/upload/ - IoT rain gauge sensor upload"""
        payload = {
            "location_id": 1,
            "sensor_id": "TEST_RAIN_001",
            "sensor_type": "rain_gauge",
            "value": 25.0,
            "unit": "mm"
        }
        response = requests.post(f"{BASE_URL}/api/iot/upload/", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data['status'] == 'success'
        print(f"✓ IoT rain gauge upload successful")
    
    def test_upload_iot_data_out_of_range(self):
        """POST /api/iot/upload/ - value out of range should return 400"""
        payload = {
            "location_id": 1,
            "sensor_id": "TEST_ULTRASONIC_002",
            "sensor_type": "ultrasonic",
            "value": 100.0,  # Out of range (max is 50)
            "unit": "meters"
        }
        response = requests.post(f"{BASE_URL}/api/iot/upload/", json=payload)
        assert response.status_code == 400
        data = response.json()
        assert 'error' in data
        print(f"✓ Out of range IoT data returns 400: {data['error']}")
    
    def test_upload_iot_data_invalid_location(self):
        """POST /api/iot/upload/ - invalid location should return 404"""
        payload = {
            "location_id": 999,
            "sensor_id": "TEST_ULTRASONIC_003",
            "sensor_type": "ultrasonic",
            "value": 3.5,
            "unit": "meters"
        }
        response = requests.post(f"{BASE_URL}/api/iot/upload/", json=payload)
        assert response.status_code == 404
        data = response.json()
        assert 'error' in data
        print(f"✓ Invalid location IoT upload returns 404")


class TestAlertsEndpoints:
    """Flood alerts endpoint tests"""
    
    def test_get_alerts(self):
        """GET /api/alerts/ - returns flood alerts"""
        response = requests.get(f"{BASE_URL}/api/alerts/")
        assert response.status_code == 200
        data = response.json()
        
        assert 'total_alerts' in data
        assert 'alerts' in data
        assert isinstance(data['alerts'], list)
        
        # If there are alerts, verify structure
        if len(data['alerts']) > 0:
            alert = data['alerts'][0]
            assert 'severity' in alert
            assert 'message' in alert
            assert 'triggered_at' in alert
            assert 'is_active' in alert
        
        print(f"✓ Alerts endpoint: {data['total_alerts']} alerts")
    
    def test_get_alerts_by_location(self):
        """GET /api/alerts/?location_id=1 - returns alerts for specific location"""
        response = requests.get(f"{BASE_URL}/api/alerts/", params={'location_id': 1})
        assert response.status_code == 200
        data = response.json()
        assert 'total_alerts' in data
        assert 'alerts' in data
        print(f"✓ Location-specific alerts: {data['total_alerts']} alerts for location 1")
    
    def test_get_active_alerts(self):
        """GET /api/alerts/?is_active=true - returns only active alerts"""
        response = requests.get(f"{BASE_URL}/api/alerts/", params={'is_active': 'true'})
        assert response.status_code == 200
        data = response.json()
        
        # All returned alerts should be active
        for alert in data['alerts']:
            assert alert['is_active'] == True
        
        print(f"✓ Active alerts filter: {data['total_alerts']} active alerts")


class TestTriggerFetchEndpoint:
    """Admin trigger fetch endpoint tests"""
    
    def test_trigger_data_fetch(self):
        """POST /api/admin/trigger-fetch/1/ - triggers Open-Meteo weather data fetch"""
        response = requests.post(f"{BASE_URL}/api/admin/trigger-fetch/1/", timeout=60)
        assert response.status_code == 200
        data = response.json()
        
        assert data['status'] == 'completed'
        assert 'location' in data
        assert data['location'] == 'New Orleans'
        assert 'fetch_result' in data
        assert 'forecast_result' in data
        assert 'message' in data
        
        print(f"✓ Trigger fetch completed: {data['message']}")
    
    def test_trigger_data_fetch_invalid_location(self):
        """POST /api/admin/trigger-fetch/999/ - invalid location should return 404"""
        response = requests.post(f"{BASE_URL}/api/admin/trigger-fetch/999/")
        assert response.status_code == 404
        data = response.json()
        assert 'error' in data
        print(f"✓ Invalid location trigger fetch returns 404")


class TestLegacyEndpoints:
    """Legacy endpoint tests for backward compatibility"""
    
    def test_get_system_status(self):
        """GET /api/status/ - system status"""
        response = requests.get(f"{BASE_URL}/api/status/")
        assert response.status_code == 200
        data = response.json()
        
        assert data['status'] == 'operational'
        assert data['service'] == 'Flood Prediction System'
        assert data['version'] == '3.0'
        assert 'total_locations' in data
        assert data['total_locations'] == 8
        
        print(f"✓ System status: {data['status']}, {data['total_locations']} locations")
    
    def test_get_trends(self):
        """GET /api/trends/?location_id=1 - legacy trends endpoint"""
        response = requests.get(f"{BASE_URL}/api/trends/", params={'location_id': 1, 'hours': 24})
        assert response.status_code == 200
        data = response.json()
        
        assert 'rainfall_trend' in data
        assert 'river_level_trend' in data
        assert 'soil_moisture_trend' in data
        
        print(f"✓ Legacy trends: {len(data['rainfall_trend'])} rainfall points")
    
    def test_get_history(self):
        """GET /api/history/?location_id=1 - prediction history"""
        response = requests.get(f"{BASE_URL}/api/history/", params={'location_id': 1, 'limit': 20})
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        print(f"✓ Prediction history: {len(data)} records")


# Fixtures
@pytest.fixture(scope="session", autouse=True)
def setup_base_url():
    """Ensure BASE_URL is set"""
    global BASE_URL
    if not BASE_URL:
        BASE_URL = 'https://hydro-risk-ai.preview.emergentagent.com'
    print(f"\n=== Testing against: {BASE_URL} ===\n")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
