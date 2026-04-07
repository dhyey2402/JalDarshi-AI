import requests
import json
import sys

BASE_URL = "http://localhost:8001"

def test_api():
    print(f"--- API Runtime Audit (Target: {BASE_URL}) ---")
    
    endpoints = [
        ("/api/health/", "GET", None),
        ("/api/locations/", "GET", None),
        ("/api/all-locations-data/", "GET", None),
        ("/api/forecast/7-day/9/", "GET", None),
        ("/api/predictions/real-time/9/", "GET", None),
        ("/api/trends/raw/9/", "GET", {"days": 10}),
        ("/api/alerts/", "GET", None),
        ("/api/system/health/", "GET", None),
    ]
    
    overall_success = True
    
    for path, method, params in endpoints:
        url = f"{BASE_URL}{path}"
        try:
            if method == "GET":
                response = requests.get(url, params=params, timeout=30)
            else:
                response = requests.post(url, json=params, timeout=30)
                
            status = response.status_code
            if status == 200 or status == 201:
                print(f"✓ {method} {path} - Success ({status})")
                # Sample data check
                data = response.json()
                if "7-day" in path:
                    print(f"  [Forecast] Days: {len(data.get('forecast_days', []))}")
                elif "real-time" in path:
                    print(f"  [Prediction] Risk: {data.get('risk_level')}, Prob: {data.get('flood_probability')}")
            else:
                print(f"✗ {method} {path} - FAILED ({status})")
                print(f"  Error: {response.text[:100]}")
                overall_success = False
        except Exception as e:
            print(f"✗ {method} {path} - ERROR: {str(e)}")
            overall_success = False
            
    return overall_success

if __name__ == "__main__":
    if test_api():
        print("\n✅ API VERIFICATION: ALL ENDPOINTS FUNCTIONAL.")
        sys.exit(0)
    else:
        print("\n❌ API VERIFICATION: SOME ENDPOINTS FAILED.")
        sys.exit(1)
