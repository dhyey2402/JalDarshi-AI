import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_BACKEND_URL 
  ? `${process.env.REACT_APP_BACKEND_URL}/api` 
  : 'http://localhost:8001/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 60000,
});

export const floodAPI = {
  // Location APIs
  getLocations: async () => {
    const response = await api.get('/locations/');
    return response.data;
  },

  getLocationMap: async () => {
    const response = await api.get('/locations/map/');
    return response.data;
  },

  getAllLocationsData: async () => {
    const response = await api.get('/all-locations-data/');
    return response.data;
  },

  getCurrentData: async (locationId) => {
    const response = await api.get('/current-data/', { params: { location_id: locationId } });
    return response.data;
  },

  getHistory: async (locationId, limit = 50) => {
    const response = await api.get('/history/', { params: { location_id: locationId, limit } });
    return response.data;
  },

  getTrends: async (locationId, hours = 24) => {
    const response = await api.get('/trends/', { params: { location_id: locationId, hours } });
    return response.data;
  },

  getSystemStatus: async () => {
    const response = await api.get('/status/');
    return response.data;
  },

  healthCheck: async () => {
    const response = await api.get('/health/');
    return response.data;
  },

  // Phase 4: Real Weather & AI Forecasting APIs
  get7DayForecast: async (locationId) => {
    const response = await api.get(`/forecast/7-day/${locationId}/`);
    return response.data;
  },

  getHistoricalTrends: async (locationId, days = 10) => {
    const response = await api.get(`/trends/raw/${locationId}/`, { params: { days } });
    return response.data;
  },

  getRealTimePrediction: async (locationId) => {
    const response = await api.get(`/predictions/real-time/${locationId}/`);
    return response.data;
  },

  triggerDataFetch: async (locationId) => {
    const response = await api.post(`/admin/trigger-fetch/${locationId}/`);
    return response.data;
  },

  getAlerts: async (locationId, isActive = true) => {
    const params = {};
    if (locationId) params.location_id = locationId;
    if (isActive !== null) params.is_active = isActive;
    const response = await api.get('/alerts/', { params });
    return response.data;
  },

  getSystemHealth: async () => {
    const response = await api.get('/system/health/');
    return response.data;
  },

  uploadIoTData: async (data) => {
    const response = await api.post('/iot/upload/', data);
    return response.data;
  },
};

export default api;