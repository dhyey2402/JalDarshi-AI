import random
import time
from django.utils import timezone

class MultiLocationManager:
    """Legacy v2.0 simulation manager for multi-location flood data."""
    def __init__(self):
        # location_id -> state
        self.location_states = {}
        # Phases: dry, light_rain, moderate_rain, heavy_rain, clearing
        self.phases = ['dry', 'light_rain', 'moderate_rain', 'heavy_rain', 'clearing']
        self.phase_meta = {
            'dry': {'rain': 0.0, 'river_change': -0.15, 'soil_change': -2.0},
            'light_rain': {'rain': 15.0, 'river_change': 0.1, 'soil_change': 2.0},
            'moderate_rain': {'rain': 45.0, 'river_change': 0.3, 'soil_change': 5.0},
            'heavy_rain': {'rain': 120.0, 'river_change': 0.5, 'soil_change': 8.0},
            'clearing': {'rain': 5.0, 'river_change': -0.05, 'soil_change': -0.5},
        }

    def get_location_state(self, location_id):
        location_id = str(location_id)
        if location_id not in self.location_states:
            self.location_states[location_id] = {
                'weather_phase': 'dry',
                'phase_start': time.time(),
                'river_water_level': 1.5,
                'soil_moisture': 30.0,
                'temperature': 25.0,
                'humidity': 60.0
            }
        
        state = self.location_states[location_id]
        
        # Simple phase progression logic for demo
        # virtual hour is ~45s for dashboard refresh
        if time.time() - state['phase_start'] > 45: 
             # 20% chance to change phase
             if random.random() < 0.2:
                 current_idx = self.phases.index(state['weather_phase'])
                 new_idx = (current_idx + 1) % len(self.phases)
                 state['weather_phase'] = self.phases[new_idx]
                 state['phase_start'] = time.time()
        
        return state

    def generate_data_for_location(self, location_id):
        location_id = str(location_id)
        state = self.get_location_state(location_id)
        phase = state['weather_phase']
        meta = self.phase_meta[phase]
        
        # Apply updates
        state['river_water_level'] = max(1.0, min(15.0, state['river_water_level'] + meta['river_change'] + random.uniform(-0.05, 0.05)))
        state['soil_moisture'] = max(10.0, min(99.0, state['soil_moisture'] + meta['soil_change'] + random.uniform(-1.0, 1.0)))
        
        # Rainfall depends on phase
        rain = meta['rain'] + random.uniform(-meta['rain']*0.1, meta['rain']*0.1) if meta['rain'] > 0 else 0.0
        
        return {
            'location_id': int(location_id),
            'rainfall_intensity': rain,
            'river_water_level': state['river_water_level'],
            'soil_moisture': state['soil_moisture'],
            'temperature': state['temperature'] + random.uniform(-0.5, 0.5),
            'humidity': state['humidity'] + random.uniform(-2.0, 2.0),
            'data_source': 'realistic_simulation'
        }

    def generate_data_for_all_locations(self, location_ids):
        return {int(lid): self.generate_data_for_location(lid) for lid in location_ids}

multi_location_manager = MultiLocationManager()
