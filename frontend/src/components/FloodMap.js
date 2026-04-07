import React, { useState, useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { AlertTriangle, AlertCircle, CheckCircle, Activity, Droplets } from 'lucide-react';

// Fix Leaflet default icon issue
import icon from 'leaflet/dist/images/marker-icon.png';
import iconShadow from 'leaflet/dist/images/marker-shadow.png';

let DefaultIcon = L.icon({
  iconUrl: icon,
  shadowUrl: iconShadow,
  iconSize: [25, 41],
  iconAnchor: [12, 41]
});

L.Marker.prototype.options.icon = DefaultIcon;

// Custom marker icons based on risk level
const createCustomIcon = (riskLevel) => {
  const colors = {
    LOW: '#10B981',
    MEDIUM: '#F59E0B',
    HIGH: '#EF4444',
    UNKNOWN: '#71717A'
  };

  const color = colors[riskLevel] || colors.UNKNOWN;

  return L.divIcon({
    className: 'custom-marker',
    html: `
      <div style="
        width: 32px;
        height: 32px;
        background-color: ${color};
        border: 3px solid white;
        border-radius: 50%;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        display: flex;
        align-items: center;
        justify-center;
      ">
        <div style="
          width: 12px;
          height: 12px;
          background-color: white;
          border-radius: 50%;
        "></div>
      </div>
    `,
    iconSize: [32, 32],
    iconAnchor: [16, 32],
    popupAnchor: [0, -32]
  });
};

const getRiskIcon = (level) => {
  switch (level) {
    case 'HIGH': return <AlertTriangle className="w-4 h-4 text-red-400" />;
    case 'MEDIUM': return <AlertCircle className="w-4 h-4 text-amber-400" />;
    case 'LOW': return <CheckCircle className="w-4 h-4 text-emerald-400" />;
    default: return <Activity className="w-4 h-4 text-zinc-400" />;
  }
};

const getRiskColor = (level) => {
  switch (level) {
    case 'HIGH': return 'text-red-400';
    case 'MEDIUM': return 'text-amber-400';
    case 'LOW': return 'text-emerald-400';
    default: return 'text-zinc-400';
  }
};

const FloodMap = ({ locations, onLocationSelect, selectedLocationId }) => {
  const [mapCenter] = useState([20.5937, 78.9629]); // Center of India
  const [mapZoom] = useState(4);

  if (!locations || locations.length === 0) {
    return (
      <div className="card-base h-full flex items-center justify-center" data-testid="map-loading">
        <p className="text-zinc-400">Loading map...</p>
      </div>
    );
  }

  return (
    <div className="card-base h-full overflow-hidden" data-testid="flood-map">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-xl sm:text-2xl tracking-tight font-semibold text-white flex items-center gap-2">
          <Droplets className="w-6 h-6 text-blue-500" />
          Regional Flood Risk Map
        </h3>
        <span className="text-xs text-zinc-400 font-mono">
          {locations.length} locations
        </span>
      </div>

      <div className="h-[500px] rounded-md overflow-hidden border border-zinc-800" style={{ backgroundColor: '#18181B' }}>
        <MapContainer
          center={mapCenter}
          zoom={mapZoom}
          style={{ height: '100%', width: '100%' }}
          zoomControl={true}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          
          {locations.map((location) => (
            <Marker
              key={location.location_id}
              position={[location.latitude, location.longitude]}
              icon={createCustomIcon(location.risk_level)}
              eventHandlers={{
                click: () => onLocationSelect(location.location_id)
              }}
            >
              <Popup>
                <div className="p-2" style={{ color: '#09090B' }}>
                  <h4 className="font-bold text-base mb-2">{location.location_name}</h4>
                  <div className="space-y-1 text-sm">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold">Risk:</span>
                      <span className={`font-bold ${getRiskColor(location.risk_level)}`}>
                        {location.risk_level}
                      </span>
                    </div>
                    <div>
                      <span className="font-semibold">Phase:</span> {location.weather_phase?.replace('_', ' ').toUpperCase()}
                    </div>
                    <div>
                      <span className="font-semibold">Rainfall:</span> {location.rainfall_intensity?.toFixed(1)} mm/h
                    </div>
                    <div>
                      <span className="font-semibold">River:</span> {location.river_water_level?.toFixed(1)} m
                    </div>
                  </div>
                  <button
                    onClick={() => onLocationSelect(location.location_id)}
                    className="mt-3 w-full px-3 py-1.5 bg-blue-600 text-white rounded text-sm font-medium hover:bg-blue-700"
                  >
                    View Details
                  </button>
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>

      {/* Legend */}
      <div className="mt-4 flex items-center gap-6 text-sm">
        <span className="text-zinc-400 font-mono">Risk Levels:</span>
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 rounded-full bg-emerald-500"></div>
          <span className="text-zinc-300">LOW</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 rounded-full bg-amber-500"></div>
          <span className="text-zinc-300">MEDIUM</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 rounded-full bg-red-500"></div>
          <span className="text-zinc-300">HIGH</span>
        </div>
      </div>
    </div>
  );
};

export default FloodMap;