import React, { useState, useEffect } from 'react';
import RiskOverview from './RiskOverview';
import MetricCard from './MetricCard';
import TrendChart from './TrendChart';
import HistoryPanel from './HistoryPanel';
import ForecastChart from './ForecastChart';
import HistoricalTrends from './HistoricalTrends';
import AlertsPanel from './AlertsPanel';
import { floodAPI } from '../services/api';
import { RefreshCw, AlertTriangle, Activity, Cloud, Database } from 'lucide-react';

const Dashboard = ({ currentData, loading, error, onRefresh, locationId, onLocationChange, locations }) => {
  const [trends, setTrends] = useState({ rainfall_trend: [], river_level_trend: [], soil_moisture_trend: [] });
  const [history, setHistory] = useState([]);
  const [loadingTrends, setLoadingTrends] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);

  // Phase 4 state
  const [forecast, setForecast] = useState(null);
  const [loadingForecast, setLoadingForecast] = useState(false);
  const [historicalTrends, setHistoricalTrends] = useState(null);
  const [loadingHistorical, setLoadingHistorical] = useState(false);
  const [alerts, setAlerts] = useState(null);
  const [loadingAlerts, setLoadingAlerts] = useState(false);
  const [fetchingWeather, setFetchingWeather] = useState(false);

  useEffect(() => {
    if (locationId) {
      fetchTrends();
      fetchHistory();
      fetchForecast();
      fetchHistoricalTrends();
      fetchAlerts();
    }
  }, [locationId]);

  useEffect(() => {
    if (!autoRefresh || !locationId) return;
    const interval = setInterval(() => {
      onRefresh();
      fetchTrends();
    }, 45000);
    return () => clearInterval(interval);
  }, [autoRefresh, onRefresh, locationId]);

  const fetchTrends = async () => {
    if (!locationId) return;
    try {
      setLoadingTrends(true);
      const data = await floodAPI.getTrends(locationId, 24);
      setTrends(data);
    } catch (err) {
      console.error('Error fetching trends:', err);
    } finally {
      setLoadingTrends(false);
    }
  };

  const fetchHistory = async () => {
    if (!locationId) return;
    try {
      const data = await floodAPI.getHistory(locationId, 20);
      setHistory(data);
    } catch (err) {
      console.error('Error fetching history:', err);
    }
  };

  const fetchForecast = async () => {
    if (!locationId) return;
    try {
      setLoadingForecast(true);
      const data = await floodAPI.get7DayForecast(locationId);
      setForecast(data);
    } catch (err) {
      console.error('Error fetching forecast:', err);
      setForecast(null);
    } finally {
      setLoadingForecast(false);
    }
  };

  const fetchHistoricalTrends = async () => {
    if (!locationId) return;
    try {
      setLoadingHistorical(true);
      const data = await floodAPI.getHistoricalTrends(locationId, 10);
      setHistoricalTrends(data);
    } catch (err) {
      console.error('Error fetching historical trends:', err);
      setHistoricalTrends(null);
    } finally {
      setLoadingHistorical(false);
    }
  };

  const fetchAlerts = async () => {
    if (!locationId) return;
    try {
      setLoadingAlerts(true);
      const data = await floodAPI.getAlerts(locationId, true);
      setAlerts(data);
    } catch (err) {
      console.error('Error fetching alerts:', err);
    } finally {
      setLoadingAlerts(false);
    }
  };

  const handleTriggerFetch = async () => {
    if (!locationId) return;
    try {
      setFetchingWeather(true);
      await floodAPI.triggerDataFetch(locationId);
      // Refresh all data after fetch
      await Promise.all([fetchForecast(), fetchHistoricalTrends(), fetchAlerts()]);
    } catch (err) {
      console.error('Error triggering fetch:', err);
    } finally {
      setFetchingWeather(false);
    }
  };

  if (loading && !currentData) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]" data-testid="loading-state">
        <div className="text-center">
          <RefreshCw className="w-12 h-12 text-blue-500 animate-spin mx-auto mb-4" />
          <p className="text-zinc-400 font-mono">Loading environmental data...</p>
        </div>
      </div>
    );
  }

  if (error && !currentData) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]" data-testid="error-state">
        <div className="text-center card-base max-w-md">
          <AlertTriangle className="w-12 h-12 text-amber-500 mx-auto mb-4" />
          <p className="text-zinc-300 mb-4">{error}</p>
          <button onClick={onRefresh} className="btn-primary" data-testid="retry-button">
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (!locationId) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]" data-testid="no-location">
        <div className="text-center card-base max-w-md">
          <p className="text-zinc-300 mb-4">Please select a location to view dashboard</p>
        </div>
      </div>
    );
  }

  const envData = currentData?.environmental_data || {};
  const prediction = currentData?.prediction || {};
  const location = currentData?.location || {};

  return (
    <div className="space-y-6" data-testid="dashboard">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h2 className="text-2xl sm:text-3xl tracking-tight font-bold text-white">
            {location.name || 'Loading...'}
          </h2>
          <p className="text-sm text-zinc-400 mt-1 flex items-center gap-2 flex-wrap">
            {location.region && `${location.region}, ${location.country}`}
            {currentData?.weather_phase && (
              <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs bg-blue-500/10 border border-blue-500/30 text-blue-400">
                <Activity className="w-3 h-3" />
                {currentData.weather_phase.replace('_', ' ').toUpperCase()}
              </span>
            )}
            <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs bg-teal-500/10 border border-teal-500/30 text-teal-400">
              <Cloud className="w-3 h-3" />
              Open-Meteo + AI
            </span>
          </p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <button
            onClick={handleTriggerFetch}
            disabled={fetchingWeather}
            className="flex items-center gap-2 px-4 py-2 rounded-md bg-teal-600 hover:bg-teal-700 disabled:opacity-50 transition-colors text-sm font-medium text-white"
            data-testid="fetch-weather-button"
          >
            <Database className={`w-4 h-4 ${fetchingWeather ? 'animate-spin' : ''}`} />
            {fetchingWeather ? 'Fetching...' : 'Fetch Weather'}
          </button>
          <button
            onClick={() => setAutoRefresh(!autoRefresh)}
            className={`flex items-center gap-2 px-4 py-2 rounded-md transition-colors text-sm font-medium ${
              autoRefresh
                ? 'bg-emerald-600 hover:bg-emerald-700 text-white'
                : 'bg-zinc-800 hover:bg-zinc-700 text-zinc-300'
            }`}
            data-testid="auto-refresh-toggle"
          >
            <RefreshCw className={`w-4 h-4 ${autoRefresh ? 'animate-spin' : ''}`} />
            {autoRefresh ? 'Auto (45s)' : 'Manual'}
          </button>
          <button
            onClick={onRefresh}
            className="flex items-center gap-2 px-4 py-2 rounded-md bg-zinc-800 hover:bg-zinc-700 transition-colors text-sm font-medium"
            data-testid="refresh-button"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
        </div>
      </div>

      {/* Row 1: Risk + Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <RiskOverview
          riskLevel={prediction.risk_level || 'LOW'}
          probability={prediction.risk_probability || 0}
          confidence={prediction.confidence_score || 0}
          probabilities={prediction.probabilities || {}}
        />
        <MetricCard
          title="Rainfall"
          value={envData.rainfall_intensity || 0}
          unit="mm/h"
          status={envData.rainfall_intensity > 50 ? 'warning' : 'normal'}
        />
        <MetricCard
          title="River Level"
          value={envData.river_water_level || 0}
          unit="m"
          status={envData.river_water_level > 8 ? 'warning' : 'normal'}
        />
        <MetricCard
          title="Soil Moisture"
          value={envData.soil_moisture || 0}
          unit="%"
          status={envData.soil_moisture > 70 ? 'warning' : 'normal'}
        />
      </div>

      {/* Row 2: 7-Day Forecast + Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2">
          <ForecastChart
            forecastData={forecast?.forecast_days}
            loading={loadingForecast}
          />
        </div>
        <div className="lg:col-span-1">
          <AlertsPanel alerts={alerts} loading={loadingAlerts} />
        </div>
      </div>

      {/* Row 3: Historical Trends */}
      <HistoricalTrends trendData={historicalTrends} loading={loadingHistorical} />

      {/* Row 4: Real-time charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <TrendChart
          title="Rainfall Intensity"
          data={trends.rainfall_trend}
          dataKey="value"
          color="#3B82F6"
          unit="mm/h"
        />
        <TrendChart
          title="River Water Level"
          data={trends.river_level_trend}
          dataKey="value"
          color="#10B981"
          unit="m"
        />
      </div>

      {/* Row 5: Prediction History */}
      <HistoryPanel history={history} />
    </div>
  );
};

export default Dashboard;
