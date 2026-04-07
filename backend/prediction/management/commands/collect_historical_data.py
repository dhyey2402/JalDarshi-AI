import os
import time
import requests
import pandas as pd
from datetime import datetime, date
from django.core.management.base import BaseCommand
from prediction.models import Location

class Command(BaseCommand):
    help = "Collects 10 years of historical weather data from Open-Meteo for configured locations."

    def add_arguments(self, parser):
        parser.add_argument(
            '--start-year',
            type=int,
            default=2016,
            help='Start year for data collection (e.g., 2016)'
        )
        parser.add_argument(
            '--end-year',
            type=int,
            default=2025,
            help='End year for data collection (e.g., 2025)'
        )

    def handle(self, *args, **kwargs):
        start_year = kwargs['start_year']
        end_year = kwargs['end_year']
        
        self.stdout.write(self.style.SUCCESS(f"Starting historical data collection ({start_year}-{end_year})..."))
        
        locations = Location.objects.all()
        if not locations.exists():
            self.stdout.write(self.style.ERROR("No locations found in the database. Run seed_locations first."))
            return

        all_dataframes = []

        for loc in locations:
            self.stdout.write(f"\nProcessing location: {loc.name} (ID: {loc.id})...")
            city_dfs = []
            
            # Year-wise batching to avoid API limits
            for year in range(start_year, end_year + 1):
                start_date = f"{year}-01-01"
                end_date = f"{year}-12-31"
                
                self.stdout.write(f"  Fetching data for {year}...")
                
                url = "https://archive-api.open-meteo.com/v1/archive"
                params = {
                    "latitude": loc.latitude,
                    "longitude": loc.longitude,
                    "start_date": start_date,
                    "end_date": end_date,
                    "hourly": "temperature_2m,relative_humidity_2m,precipitation",
                    "timezone": "UTC"
                }

                try:
                    response = requests.get(url, params=params, timeout=30)
                    response.raise_for_status()
                    data = response.json()
                    
                    if "hourly" in data:
                        df_year = pd.DataFrame(data["hourly"])
                        df_year['location_id'] = loc.id
                        df_year['location_name'] = loc.name
                        city_dfs.append(df_year)
                    else:
                        self.stdout.write(self.style.WARNING(f"    No hourly data returned for {year}."))

                except requests.exceptions.RequestException as e:
                    self.stdout.write(self.style.ERROR(f"    Error fetching data for {year}: {e}"))
                
                # Small delay to respect rate limits
                time.sleep(1)

            if city_dfs:
                city_full_df = pd.concat(city_dfs, ignore_index=True)
                all_dataframes.append(city_full_df)
                self.stdout.write(self.style.SUCCESS(f"  -> Collected {len(city_full_df)} rows for {loc.name}."))
            else:
                self.stdout.write(self.style.WARNING(f"  -> No data collected for {loc.name}."))

        if not all_dataframes:
            self.stdout.write(self.style.ERROR("No data collected across all locations. Exiting."))
            return

        # Combine all locations
        final_df = pd.concat(all_dataframes, ignore_index=True)
        
        self.stdout.write("\nCleaning data...")
        # 1. Convert time to datetime
        final_df['time'] = pd.to_datetime(final_df['time'])
        final_df = final_df.sort_values(by=['location_id', 'time']).reset_index(drop=True)
        
        # 2. Rename columns to match existing pipeline
        final_df = final_df.rename(columns={
            'time': 'timestamp',
            'precipitation': 'rainfall_intensity',
            'temperature_2m': 'temperature',
            'relative_humidity_2m': 'humidity'
        })
        
        # 3. Handle missing values (forward fill then backward fill)
        missing_counts = final_df[['rainfall_intensity', 'temperature', 'humidity']].isna().sum()
        self.stdout.write(f"Initial missing values:\n{missing_counts.to_string()}")
        
        for col in ['rainfall_intensity', 'temperature', 'humidity']:
            final_df[col] = pd.to_numeric(final_df[col], errors='coerce')
        
        # Group by location to prevent filling across cities
        final_df = final_df.groupby('location_id', group_keys=False).apply(
            lambda g: g.assign(
                rainfall_intensity=g['rainfall_intensity'].ffill().bfill().fillna(0),
                temperature=g['temperature'].ffill().bfill().fillna(20.0),
                humidity=g['humidity'].ffill().bfill().fillna(60.0)
            )
        )
        
        # Data versioning
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create data directory if it doesn't exist
        from django.conf import settings
        base_dir = getattr(settings, 'BASE_DIR', os.getcwd())
        data_dir = os.path.join(base_dir, 'data')
        os.makedirs(data_dir, exist_ok=True)
        
        csv_filename = f"historical_weather_data_{timestamp_str}.csv"
        csv_path = os.path.join(data_dir, csv_filename)
        
        self.stdout.write(f"\nSaving {len(final_df)} rows to {csv_path}...")
        final_df.to_csv(csv_path, index=False)
        
        self.stdout.write(self.style.SUCCESS(f"Successfully created versioned dataset: {csv_filename}"))