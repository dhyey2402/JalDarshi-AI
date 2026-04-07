#!/bin/bash
# AI Flood Prediction System - Initialization Script

echo "==================================================================="
echo "AI FLOOD PREDICTION SYSTEM v3.0 - INITIALIZATION"
echo "==================================================================="

# 1. Update requirements
echo "\n[1/10] Updating requirements.txt..."
pip freeze > /app/backend/requirements.txt

# 2. Install Redis (if not installed)
echo "\n[2/10] Installing Redis..."
apt-get update -qq && apt-get install -y redis-server -qq

# 3. Start Redis
echo "\n[3/10] Starting Redis server..."
redis-server --daemonize yes
sleep 2
redis-cli ping

# 4. Run migrations
echo "\n[4/10] Running database migrations..."
cd /app/backend
python manage.py makemigrations prediction
python manage.py migrate

# 5. Seed locations (if not exists)
echo "\n[5/10] Seeding location data..."
python manage.py seed_locations

# 6. Train ML model
echo "\n[6/10] Training advanced ML model (this may take 2-3 minutes)..."
python << 'PYEOF'
from services.advanced_ml_model import advanced_model
from services.feature_engineering import feature_engineer
print("Starting model training...")
accuracy = advanced_model.train_advanced_model(feature_engineer)
print(f"\nModel training complete! Accuracy: {accuracy*100:.2f}%")
PYEOF

# 7. Start Celery worker
echo "\n[7/10] Starting Celery worker..."
celery -A flood_system worker -l info --detach --logfile=/var/log/celery_worker.log

# 8. Start Celery beat
echo "\n[8/10] Starting Celery beat scheduler..."
celery -A flood_system beat -l info --detach --logfile=/var/log/celery_beat.log

# 9. Restart Django
echo "\n[9/10] Restarting Django backend..."
sudo supervisorctl restart django
sleep 3

# 10. Test system
echo "\n[10/10] Testing system health..."
curl -s http://localhost:8001/api/system/health/ | python3 -m json.tool

echo "\n==================================================================="
echo "INITIALIZATION COMPLETE!"
echo "==================================================================="
echo "\nAvailable Endpoints:"
echo "  - System Health: http://localhost:8001/api/system/health/"
echo "  - 7-Day Forecast: http://localhost:8001/api/forecast/7-day/<location_id>/"
echo "  - Historical Trends: http://localhost:8001/api/historical/trends/<location_id>/"
echo "  - Real-time Prediction: http://localhost:8001/api/predictions/real-time/<location_id>/"
echo "  - IoT Upload: http://localhost:8001/api/iot/upload/"
echo "  - Alerts: http://localhost:8001/api/alerts/"
echo "\nTrigger data fetch manually:"
echo "  curl -X POST http://localhost:8001/api/admin/trigger-fetch/1/"
echo "\n==================================================================="
