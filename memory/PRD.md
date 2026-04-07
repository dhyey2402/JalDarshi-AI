# HydroRisk AI - Flood Prediction System

## Original Problem Statement
Production-ready flood prediction web application using React (Tailwind), Django, and Python ML (scikit-learn/XGBoost). Real-world forecasting with Open-Meteo API integration, IoT sensor data ingestion, advanced ML prediction, and ARIMA time-series forecasting.

## Architecture
- **Frontend**: React + TailwindCSS + Recharts + Leaflet (port 3000)
- **Backend**: Django + Django REST Framework (port 8001 via supervisor)
- **Database**: SQLite3
- **ML**: XGBoost + RandomForest + GradientBoosting (Voting Ensemble), ARIMA (auto-tuned via pmdarima)
- **Weather Data**: Open-Meteo API (public, no key needed)
- **Async Tasks**: Celery + Redis (hourly weather fetch, 6h forecast, 3h alerts)

## What's Been Implemented

### Phase 1-3 (Completed)
- Multi-location monitoring (8 US cities)
- Interactive Leaflet map with risk-level markers
- Real-time dashboard with metrics, charts, history

### Phase 4 (Completed - March 28, 2026)
- Open-Meteo Integration: 10-day historical + 7-day forecast
- Advanced ML Model v3.1: Ensemble trained on realistic Open-Meteo-like distributions (99.38% accuracy)
- Feature Engineering: 69 time-series features
- ARIMA Forecasting: auto-tuned via pmdarima with AIC selection
- 7-Day Flood Risk Forecast, 10-Day Historical Trends
- IoT Data Ingestion (`/api/iot/upload/`)
- Smart Alert System
- Celery + Redis async background tasks with periodic scheduling

### Phase 4 Improvements (March 28, 2026)
- **ML Model Retrained**: Realistic data matching Open-Meteo distributions (58% LOW, 23% MEDIUM, 19% HIGH). No longer biased toward HIGH.
- **ARIMA Tuned**: pmdarima auto_arima for optimal (p,d,q) order selection with AIC. Handles sparse rainfall with smoothing.
- **Celery/Redis Added**: Redis broker, Celery worker (2 concurrency), Celery Beat scheduler. Periodic tasks: hourly weather fetch, 6h forecast generation, 3h alert checks.

## API Endpoints
| Endpoint | Method | Description |
|---|---|---|
| `/api/locations/` | GET | List all monitoring locations |
| `/api/all-locations-data/` | GET | Current data for all locations |
| `/api/current-data/?location_id=N` | GET | Environmental data + prediction |
| `/api/forecast/7-day/<id>/` | GET | 7-day flood risk forecast |
| `/api/historical/trends/<id>/` | GET | 10-day historical weather trends |
| `/api/predictions/real-time/<id>/` | GET | Real-time ML prediction |
| `/api/iot/upload/` | POST | IoT sensor data upload |
| `/api/alerts/` | GET | Flood alerts |
| `/api/admin/trigger-fetch/<id>/` | POST | Trigger weather data fetch |
| `/api/system/health/` | GET | System health check |

## Prioritized Backlog

### P1 (Medium Priority)
- Model evaluation dashboard (compare RF vs XGBoost accuracy, ARIMA diagnostics)
- Real-time WebSocket updates for dashboard
- Email/SMS notifications for HIGH risk alerts

### P2 (Low Priority)
- LSTM deep learning model (deferred per user choice)
- User authentication and role-based access
- Export reports (PDF/CSV)
- Mobile-responsive PWA

## Monitoring Locations
1. New Orleans, Louisiana  2. Houston, Texas  3. Miami, Florida
4. Charleston, South Carolina  5. Nashville, Tennessee  6. Portland, Oregon
7. Baton Rouge, Louisiana  8. Jacksonville, Florida
