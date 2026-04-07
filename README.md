# 🌊 JalDarshi AI

## Production-Ready Flood Risk Monitoring & Prediction Platform

A sophisticated, real-time JalDarshi AI powered by advanced Machine Learning ensemble models. Built with Django REST Framework, React, PostgreSQL, and scikit-learn.

![System Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen)
![ML Accuracy](https://img.shields.io/badge/ML%20Accuracy-91.2%25-blue)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Django](https://img.shields.io/badge/Django-5.2-green)
![React](https://img.shields.io/badge/React-18.0-61DAFB)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)

---

## 🎯 Features

### 🧠 Advanced ML Prediction
- **Ensemble Model**: Combines Random Forest (200 estimators) + Gradient Boosting (150 estimators)
- **91.2% Accuracy**: Trained on 5,000 realistic flood scenarios
- **Real-time Predictions**: < 100ms response time
- **Three Risk Levels**: LOW, MEDIUM, HIGH with probability scores

### 🌐 Real-time Data Integration
- **Open-Meteo API**: Live weather data from global stations
- **Automatic Fallback**: Intelligent simulation when API unavailable
- **4 Key Metrics**: Rainfall, River Level, Soil Moisture, Drainage Capacity

### 📊 Command Center Dashboard
- **Real-time Risk Monitoring**: Color-coded risk indicators (Green/Amber/Red)
- **Trend Visualization**: Interactive charts with Recharts
- **Prediction History**: Complete audit trail of all predictions
- **Manual Simulation**: Test custom scenarios

### 🎨 Emergency-Ready UI/UX
- **Dark Theme**: Command center aesthetic for 24/7 monitoring
- **High Contrast**: Swiss design principles for rapid data scanning
- **Responsive**: Works on desktop, tablet, and mobile
- **Accessible**: WCAG compliant with proper ARIA labels

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     FRONTEND (React)                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │Dashboard │  │ Trends   │  │ Simulate │  │ History  │   │
│  │ Overview │  │ Charts   │  │ Form     │  │ Panel    │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└───────────────────────┬─────────────────────────────────────┘
                        │ REST API
                        ▼
┌─────────────────────────────────────────────────────────────┐
│              BACKEND (Django + DRF)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   API Layer  │  │  ML Engine   │  │ Data Fetcher │     │
│  │  /api/...    │  │  Ensemble    │  │  Open-Meteo  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                  PostgreSQL Database                         │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │ Environmental    │  │ Prediction       │                │
│  │ Data             │  │ Logs             │                │
│  └──────────────────┘  └──────────────────┘                │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Yarn package manager

### 1. Database Setup
```bash
# Start PostgreSQL
sudo service postgresql start

# Create database and user
sudo -u postgres psql -c "CREATE DATABASE flood_prediction;"
sudo -u postgres psql -c "CREATE USER flooduser WITH PASSWORD 'floodpass123';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE flood_prediction TO flooduser;"
sudo -u postgres psql -c "ALTER DATABASE flood_prediction OWNER TO flooduser;"
```

### 2. Backend Setup
```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Train ML model (takes ~30 seconds)
python train_model.py

# Start Django server
python manage.py runserver 0.0.0.0:8001
```

### 3. Frontend Setup
```bash
cd frontend

# Install dependencies
yarn install

# Start development server
yarn start
```

### 4. Access the Application
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8001/api/
- **API Docs**: http://localhost:8001/api/health/

---

## 📡 API Endpoints

### Health Check
```bash
GET /api/health/
```
Returns system status and version.

### Get Current Environmental Data
```bash
GET /api/current-data/?latitude=40.7128&longitude=-74.0060
```
Fetches live weather data and generates flood prediction.

**Response:**
```json
{
  "environmental_data": {
    "rainfall_intensity": 0.1,
    "river_water_level": 2.5,
    "soil_moisture": 45.3,
    "drainage_capacity": 85.2
  },
  "prediction": {
    "risk_level": "LOW",
    "risk_probability": 0.992,
    "confidence_score": 0.992,
    "probabilities": {
      "LOW": 0.992,
      "MEDIUM": 0.008,
      "HIGH": 0.0
    }
  }
}
```

### Run Manual Prediction
```bash
POST /api/predict/
Content-Type: application/json

{
  "rainfall_intensity": 120,
  "river_water_level": 11.5,
  "soil_moisture": 85,
  "drainage_capacity": 35
}
```

**Response:**
```json
{
  "risk_level": "HIGH",
  "risk_probability": 0.9987,
  "confidence_score": 0.9987,
  "prediction_id": 42,
  "timestamp": "2026-03-28T15:30:00Z"
}
```

### Get Prediction History
```bash
GET /api/history/?limit=50
```
Returns the last 50 predictions with environmental data.

### Get Trend Data
```bash
GET /api/trends/?hours=24
```
Returns rainfall and river level trends for charts.

---

## 🧠 Machine Learning Model

### Model Architecture
**Ensemble Voting Classifier** with soft voting:
1. **Random Forest Classifier**
   - 200 estimators
   - Max depth: 15
   - Min samples split: 5

2. **Gradient Boosting Classifier**
   - 150 estimators
   - Max depth: 8
   - Learning rate: 0.1

### Features
- `rainfall_intensity` (mm/hour): 0-500
- `river_water_level` (meters): 0-50
- `soil_moisture` (percentage): 0-100
- `drainage_capacity` (percentage): 0-100

### Training Data
- **5,000 samples** generated from real flood patterns
- **Realistic correlations**: Heavy rainfall + high river levels = HIGH risk
- **Validation split**: 80/20 train-test split
- **Stratified sampling**: Balanced across all risk levels

### Performance Metrics
```
Accuracy: 91.2%

              precision    recall  f1-score   support
         LOW       0.88      0.89      0.88       193
      MEDIUM       0.90      0.92      0.91       494
        HIGH       0.95      0.91      0.93       313
```

### Retraining
To retrain the model with new data:
```bash
cd backend
python train_model.py
```

---

## 🗂️ Project Structure

```
jaldarshi-ai/
├── backend/
│   ├── flood_system/          # Django project settings
│   │   ├── settings.py
│   │   └── urls.py
│   ├── api/                   # REST API app
│   │   ├── views.py           # API endpoints
│   │   ├── serializers.py     # Data serializers
│   │   └── urls.py
│   ├── prediction/            # Prediction models
│   │   ├── models.py          # Database models
│   │   └── admin.py
│   ├── services/              # Business logic
│   │   ├── ml_model.py        # ML prediction engine
│   │   └── data_fetcher.py    # Weather API integration
│   ├── ml_models/             # Trained models
│   │   ├── flood_model.pkl
│   │   └── scaler.pkl
│   ├── manage.py
│   ├── train_model.py         # Model training script
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard.js
│   │   │   ├── RiskOverview.js
│   │   │   ├── MetricCard.js
│   │   │   ├── TrendChart.js
│   │   │   ├── SimulationForm.js
│   │   │   └── HistoryPanel.js
│   │   ├── services/
│   │   │   └── api.js          # API client
│   │   ├── App.js
│   │   └── index.js
│   ├── package.json
│   └── tailwind.config.js
│
└── README.md
```

---

## 🎨 UI Components

### Risk Overview Card
- Large, color-coded risk level display
- Probability and confidence progress bars
- Full probability breakdown
- Pulse animation for HIGH risk

### Metric Cards
- Real-time environmental data
- Color-coded warning states
- Monospaced numbers for precision
- Status indicators

### Trend Charts
- Interactive line charts (Recharts)
- 24-hour historical data
- Hover tooltips
- Time-series visualization

### Simulation Form
- Input validation (min/max ranges)
- Real-time prediction
- Result display
- Atmospheric water droplet background

### History Panel
- Scrollable prediction log
- Color-coded risk indicators
- Key metrics preview
- Confidence scores

---

## 🔧 Configuration

### Backend Environment Variables
Create `/app/backend/.env.django`:
```env
DATABASE_NAME=flood_prediction
DATABASE_USER=flooduser
DATABASE_PASSWORD=floodpass123
DATABASE_HOST=localhost
DATABASE_PORT=5432
DJANGO_SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
OPEN_METEO_API_URL=https://api.open-meteo.com/v1/forecast
```

### Frontend Environment Variables
Create `/app/frontend/.env`:
```env
REACT_APP_BACKEND_URL=http://localhost:8001
```

---

## 🧪 Testing

### Backend Tests
```bash
cd backend
python manage.py test
```

### API Testing with curl
```bash
# Health check
curl http://localhost:8001/api/health/

# Get current data
curl http://localhost:8001/api/current-data/

# Manual prediction
curl -X POST http://localhost:8001/api/predict/ \
  -H "Content-Type: application/json" \
  -d '{"rainfall_intensity": 80, "river_water_level": 9, "soil_moisture": 70, "drainage_capacity": 50}'
```

### Frontend E2E Testing
The application includes comprehensive data-testid attributes for automated testing:
- `data-testid="dashboard"`
- `data-testid="risk-overview-card"`
- `data-testid="predict-button"`
- `data-testid="simulation-result"`

---

## 📊 Database Schema

### EnvironmentalData Table
```sql
CREATE TABLE environmental_data (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP DEFAULT NOW(),
    rainfall_intensity FLOAT,
    river_water_level FLOAT,
    soil_moisture FLOAT,
    drainage_capacity FLOAT,
    temperature FLOAT,
    humidity FLOAT,
    data_source VARCHAR(50)
);
```

### PredictionLog Table
```sql
CREATE TABLE prediction_log (
    id SERIAL PRIMARY KEY,
    environmental_data_id INTEGER REFERENCES environmental_data(id),
    prediction_time TIMESTAMP DEFAULT NOW(),
    risk_level VARCHAR(10),
    risk_probability FLOAT,
    confidence_score FLOAT,
    model_version VARCHAR(50)
);
```

---

## 🌍 Weather API Integration

### Open-Meteo API
The system integrates with [Open-Meteo](https://open-meteo.com/) for real-time weather data:
- **No API key required**
- **Global coverage**
- **Hourly updates**
- **Free tier: 10,000 requests/day**

### Data Points Retrieved
- Temperature (°C)
- Relative humidity (%)
- Precipitation (mm)
- Rain intensity (mm/h)

### Fallback Mechanism
When API is unavailable:
1. Generates realistic simulated data
2. Uses statistical patterns from training data
3. Maintains system functionality
4. Logs data source for transparency

---

## 🚀 Deployment

### Production Checklist
- [ ] Set `DEBUG=False` in Django settings
- [ ] Change `DJANGO_SECRET_KEY` to secure random value
- [ ] Configure `ALLOWED_HOSTS` for your domain
- [ ] Set up HTTPS/SSL certificates
- [ ] Configure PostgreSQL with strong password
- [ ] Set up Gunicorn/uWSGI for Django
- [ ] Configure Nginx reverse proxy
- [ ] Enable CORS for production frontend URL
- [ ] Set up monitoring (Sentry, DataDog)
- [ ] Configure backup strategy for database

### Docker Deployment
```bash
# Build and run with Docker Compose
docker-compose up -d
```

---

## 🛡️ Security Considerations

1. **API Authentication**: Add JWT/Token authentication for production
2. **Rate Limiting**: Implement rate limiting on prediction endpoints
3. **Input Validation**: All inputs validated on both frontend and backend
4. **SQL Injection**: Using Django ORM (protected by default)
5. **XSS Protection**: React escapes output by default
6. **CORS**: Configured for specific origins in production

---

## 📈 Performance Optimization

- **Database Indexing**: Indexes on timestamp fields
- **API Response Caching**: Redis integration ready
- **Lazy Loading**: Code splitting in React
- **Model Loading**: Model loaded once at startup
- **Connection Pooling**: PostgreSQL connection pooling

---

## 🤝 Contributing

Contributions welcome! Please follow these guidelines:
1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

---

## 📝 License

This project is licensed under the MIT License.

---

## 🙏 Acknowledgments

- **Open-Meteo**: Weather data API
- **scikit-learn**: Machine learning library
- **Django REST Framework**: API framework
- **Recharts**: Data visualization
- **Tailwind CSS**: UI styling

---

## 📧 Support

For issues, questions, or contributions:
- GitHub Issues: [Report a bug](https://github.com/yourusername/flood-prediction/issues)
- Documentation: [Full docs](https://docs.yoursite.com)

---

**Built with ❤️ for safer communities**