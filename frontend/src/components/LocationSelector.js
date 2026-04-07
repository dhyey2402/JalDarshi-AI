import React from 'react';
import { MapPin, Activity } from 'lucide-react';

const LocationSelector = ({ locations, selectedLocationId, onSelectLocation, locationsData }) => {
  const getRiskColor = (level) => {
    switch (level) {
      case 'HIGH': return 'bg-red-500/20 border-red-500/50 text-red-400';
      case 'MEDIUM': return 'bg-amber-500/20 border-amber-500/50 text-amber-400';
      case 'LOW': return 'bg-emerald-500/20 border-emerald-500/50 text-emerald-400';
      default: return 'bg-zinc-800 border-zinc-700 text-zinc-400';
    }
  };

  const getLocationRisk = (locationId) => {
    const data = locationsData?.find(d => d.location_id === locationId);
    return data?.risk_level || 'UNKNOWN';
  };

  const getLocationPhase = (locationId) => {
    const data = locationsData?.find(d => d.location_id === locationId);
    return data?.weather_phase || 'unknown';
  };

  return (
    <div className="card-base" data-testid="location-selector">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-xl tracking-tight font-semibold text-white flex items-center gap-2">
          <MapPin className="w-5 h-5 text-blue-500" />
          Monitoring Locations
        </h3>
        <span className="text-xs text-zinc-400 font-mono">
          {locations.length} active
        </span>
      </div>

      <div className="space-y-2 max-h-[600px] overflow-y-auto">
        {locations.map((location) => {
          const risk = getLocationRisk(location.id);
          const phase = getLocationPhase(location.id);
          const isSelected = selectedLocationId === location.id;

          return (
            <button
              key={location.id}
              onClick={() => onSelectLocation(location.id)}
              className={`w-full text-left p-4 rounded-md border transition-all duration-200 ${
                isSelected
                  ? 'bg-blue-600/20 border-blue-500/50'
                  : 'bg-zinc-900/50 border-zinc-800 hover:border-zinc-700 hover:bg-zinc-900'
              }`}
              data-testid={`location-${location.id}`}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="font-semibold text-white">{location.name}</h4>
                    {isSelected && (
                      <Activity className="w-4 h-4 text-blue-400 animate-pulse" />
                    )}
                  </div>
                  <p className="text-xs text-zinc-400">{location.region}, {location.country}</p>
                  {phase && phase !== 'unknown' && (
                    <p className="text-xs text-zinc-500 mt-1 font-mono">
                      {phase.replace('_', ' ').toUpperCase()}
                    </p>
                  )}
                </div>
                <div className={`px-2 py-1 rounded text-xs font-bold font-mono ${getRiskColor(risk)}`}>
                  {risk}
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
};

export default LocationSelector;
