# Setup Instructions - Flood Prediction System

## Current Deployment Status

### ✅ What's Already Running
- **PostgreSQL Database**: Running on port 5432
- **Django Backend**: Running on port 8001
- **React Frontend**: Running on port 3000
- **ML Model**: Trained and loaded (91.2% accuracy)

### 🌐 Live URLs
- **Frontend Dashboard**: https://hydro-risk-ai.preview.emergentagent.com
- **Backend API**: https://hydro-risk-ai.preview.emergentagent.com/api/

---

## 🔧 Quick Commands

### Backend Management

#### View Django Logs
```bash
tail -f /var/log/supervisor/django.out.log
tail -f /var/log/supervisor/django.err.log
```

#### Restart Django
```bash
sudo supervisorctl restart django
```

#### Django Shell
```bash
cd /app/backend
python manage.py shell
```

#### Create Superuser (Admin)
```bash
cd /app/backend
python manage.py createsuperuser
```

#### Access Admin Panel
Navigate to: http://localhost:8001/admin/

### Database Management

#### Access PostgreSQL
```bash
sudo -u postgres psql flood_prediction
```

#### Common SQL Queries
```sql
-- View all predictions
SELECT * FROM prediction_predictionlog ORDER BY prediction_time DESC LIMIT 10;

-- View environmental data
SELECT * FROM prediction_environmentaldata ORDER BY timestamp DESC LIMIT 10;

-- Count predictions by risk level
SELECT risk_level, COUNT(*) FROM prediction_predictionlog GROUP BY risk_level;
```

### Frontend Management

#### View Frontend Logs
```bash
tail -f /var/log/supervisor/frontend.out.log
```

#### Restart Frontend
```bash
sudo supervisorctl restart frontend
```

#### Rebuild Frontend
```bash
cd /app/frontend
yarn build
```

---

## 🧪 Testing the System

### 1. Health Check
```bash
curl http://localhost:8001/api/health/
```

Expected output:
```json
{
  "status": "healthy",
  "service": "Flood Prediction System",
  "version": "1.0"
}
```

### 2. Get Current Environmental Data
```bash
curl http://localhost:8001/api/current-data/
```

### 3. Test LOW Risk Prediction
```bash
curl -X POST http://localhost:8001/api/predict/ \
  -H "Content-Type: application/json" \
  -d '{
    "rainfall_intensity": 10,
    "river_water_level": 2.5,
    "soil_moisture": 40,
    "drainage_capacity": 80
  }'
```

### 4. Test MEDIUM Risk Prediction
```bash
curl -X POST http://localhost:8001/api/predict/ \
  -H "Content-Type: application/json" \
  -d '{
    "rainfall_intensity": 60,
    "river_water_level": 6.5,
    "soil_moisture": 65,
    "drainage_capacity": 55
  }'
```

### 5. Test HIGH Risk Prediction
```bash
curl -X POST http://localhost:8001/api/predict/ \
  -H "Content-Type: application/json" \
  -d '{
    "rainfall_intensity": 150,
    "river_water_level": 12,
    "soil_moisture": 90,
    "drainage_capacity": 30
  }'
```

Expected output:
```json
{
  "risk_level": "HIGH",
  "risk_probability": 0.9987,
  "confidence_score": 0.9987,
  "prediction_id": 123,
  "timestamp": "2026-03-28T15:30:00Z",
  "environmental_data": {...},
  "probabilities": {
    "LOW": 0.0001,
    "MEDIUM": 0.0012,
    "HIGH": 0.9987
  }
}
```

### 6. Get Prediction History
```bash
curl http://localhost:8001/api/history/?limit=10
```

### 7. Get Trend Data
```bash
curl http://localhost:8001/api/trends/?hours=24
```

---

## 🔄 Retrain ML Model

If you need to retrain the model with new parameters:

```bash
cd /app/backend
python train_model.py
```

The training script will:
1. Generate 5,000 realistic training samples
2. Train Random Forest + Gradient Boosting ensemble
3. Evaluate on test set
4. Save model to `/app/backend/ml_models/flood_model.pkl`
5. Save scaler to `/app/backend/ml_models/scaler.pkl`

---

## 📊 Database Migrations

### Create New Migrations
```bash
cd /app/backend
python manage.py makemigrations
```

### Apply Migrations
```bash
python manage.py migrate
```

### View Migration Status
```bash
python manage.py showmigrations
```

---

## 🐛 Troubleshooting

### Backend Not Starting
```bash
# Check logs
tail -50 /var/log/supervisor/django.err.log

# Check if port 8001 is in use
sudo lsof -i :8001

# Restart Django
sudo supervisorctl restart django
```

### Frontend Not Loading
```bash
# Check logs
tail -50 /var/log/supervisor/frontend.err.log

# Clear node_modules and reinstall
cd /app/frontend
rm -rf node_modules
yarn install

# Restart frontend
sudo supervisorctl restart frontend
```

### Database Connection Issues
```bash
# Check PostgreSQL status
sudo service postgresql status

# Start PostgreSQL if stopped
sudo service postgresql start

# Test connection
psql -U flooduser -d flood_prediction -h localhost
```

### ML Model Not Loading
```bash
# Check if model files exist
ls -lh /app/backend/ml_models/

# Retrain model
cd /app/backend
python train_model.py
```

---

## 🔐 Security Notes

### Change Default Credentials

1. **Database Password**:
   ```bash
   sudo -u postgres psql -c "ALTER USER flooduser WITH PASSWORD 'your_new_secure_password';"
   ```
   Update `/app/backend/.env.django` with new password.

2. **Django Secret Key**:
   ```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
   Update `DJANGO_SECRET_KEY` in `/app/backend/.env.django`.

---

## 📦 Dependencies

### Backend (Python)
- Django 5.2
- Django REST Framework 3.17
- psycopg2-binary 2.9
- scikit-learn 1.8
- pandas 3.0
- requests 2.32

### Frontend (Node.js)
- React 18
- Tailwind CSS 3
- Recharts 3.8
- Axios 1.x
- Lucide React (icons)
- Fontsource fonts

---

## 🚀 Production Deployment

### Environment Setup
1. Set `DEBUG=False` in Django settings
2. Configure `ALLOWED_HOSTS`
3. Set up Gunicorn: `gunicorn flood_system.wsgi:application`
4. Configure Nginx as reverse proxy
5. Set up SSL/TLS certificates
6. Configure CORS for production domain

### Performance
- Use Redis for caching
- Enable PostgreSQL connection pooling
- Optimize frontend with `yarn build`
- Enable gzip compression in Nginx

---

## 📝 API Documentation

Full API documentation available at: http://localhost:8001/api/

### Available Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health/` | System health check |
| GET | `/api/current-data/` | Get current environmental data with prediction |
| POST | `/api/predict/` | Run manual flood prediction |
| GET | `/api/history/` | Get prediction history |
| GET | `/api/trends/` | Get trend data for charts |

---

## 🎯 Feature Highlights

### Real-time Features
- Live weather data from Open-Meteo API
- Automatic predictions every 5 minutes
- Real-time dashboard updates
- Trend visualization

### ML Features
- Ensemble model (Random Forest + Gradient Boosting)
- 91.2% accuracy
- Three risk levels: LOW, MEDIUM, HIGH
- Confidence scores
- Probability distributions

### UI Features
- Command center dark theme
- Color-coded risk indicators
- Interactive charts
- Manual simulation form
- Prediction history log
- Responsive design

---

## 🤝 Support

For issues or questions:
1. Check logs: `/var/log/supervisor/`
2. Review this documentation
3. Check Django logs: `python manage.py check`
4. Test API endpoints with curl

---

**System Status**: ✅ OPERATIONAL
**ML Model**: ✅ TRAINED (91.2% accuracy)
**Database**: ✅ CONNECTED
**API**: ✅ READY
**Frontend**: ✅ LIVE
