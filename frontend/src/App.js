import React, { useState, useEffect } from 'react';
import Dashboard from './components/Dashboard';
import FloodMap from './components/FloodMap';
import LocationSelector from './components/LocationSelector';
import Header from './components/Header';
import { floodAPI } from './services/api';
import { Map, BarChart3 } from 'lucide-react';
import './App.css';

function App() {
  const [locations, setLocations] = useState([]);
  const [locationsData, setLocationsData] = useState([]);
  const [selectedLocationId, setSelectedLocationId] = useState(null);
  const [currentData, setCurrentData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [viewMode, setViewMode] = useState('map'); // 'map' or 'dashboard'

  useEffect(() => {
    fetchLocations();
    fetchAllLocationsData();
  }, []);

  useEffect(() => {
    if (selectedLocationId) {
      fetchCurrentData();
    }
  }, [selectedLocationId]);

  useEffect(() => {
    const interval = setInterval(() => {
      fetchAllLocationsData();
      if (selectedLocationId) {
        fetchCurrentData();
      }
    }, 45000); // 45 seconds
    
    return () => clearInterval(interval);
  }, [selectedLocationId]);

  const fetchLocations = async () => {
    try {
      const data = await floodAPI.getLocations();
      setLocations(data);
      if (data.length > 0 && !selectedLocationId) {
        setSelectedLocationId(data[0].id);
      }
    } catch (err) {
      console.error('Error fetching locations:', err);
      setError('Failed to fetch locations');
    }
  };

  const fetchAllLocationsData = async () => {
    try {
      const data = await floodAPI.getAllLocationsData();
      setLocationsData(data);
    } catch (err) {
      console.error('Error fetching all locations data:', err);
    }
  };

  const fetchCurrentData = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await floodAPI.getCurrentData(selectedLocationId);
      setCurrentData(data);
    } catch (err) {
      console.error('Error fetching data:', err);
      setError('Failed to fetch environmental data. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleLocationSelect = (locationId) => {
    setSelectedLocationId(locationId);
    setViewMode('dashboard');
  };

  return (
    <div className="min-h-screen bg-[#09090B]">
      <Header />
      
      <main className="w-full max-w-[1800px] mx-auto p-4 sm:p-6 lg:p-8">
        {/* View Mode Toggle */}
        <div className="flex items-center gap-4 mb-6">
          <button
            onClick={() => setViewMode('map')}
            className={`flex items-center gap-2 px-4 py-2 rounded-md transition-colors text-sm font-medium ${
              viewMode === 'map'
                ? 'bg-blue-600 text-white'
                : 'bg-zinc-800 text-zinc-300 hover:bg-zinc-700'
            }`}
            data-testid="map-view-button"
          >
            <Map className="w-4 h-4" />
            Map View
          </button>
          <button
            onClick={() => setViewMode('dashboard')}
            className={`flex items-center gap-2 px-4 py-2 rounded-md transition-colors text-sm font-medium ${
              viewMode === 'dashboard'
                ? 'bg-blue-600 text-white'
                : 'bg-zinc-800 text-zinc-300 hover:bg-zinc-700'
            }`}
            data-testid="dashboard-view-button"
            disabled={!selectedLocationId}
          >
            <BarChart3 className="w-4 h-4" />
            Dashboard View
          </button>
        </div>

        {viewMode === 'map' ? (
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
            <div className="lg:col-span-1">
              <LocationSelector
                locations={locations}
                selectedLocationId={selectedLocationId}
                onSelectLocation={handleLocationSelect}
                locationsData={locationsData}
              />
            </div>
            <div className="lg:col-span-3">
              <FloodMap
                locations={locationsData}
                onLocationSelect={handleLocationSelect}
                selectedLocationId={selectedLocationId}
              />
            </div>
          </div>
        ) : (
          <Dashboard 
            currentData={currentData}
            loading={loading}
            error={error}
            onRefresh={fetchCurrentData}
            locationId={selectedLocationId}
            onLocationChange={setSelectedLocationId}
            locations={locations}
          />
        )}
      </main>
    </div>
  );
}

export default App;