from django.core.management.base import BaseCommand
from prediction.models import Location

class Command(BaseCommand):
    help = 'Seed initial monitoring locations'

    def handle(self, *args, **kwargs):
        self.stdout.write('Clearing existing locations...')
        Location.objects.all().delete()

        locations_data = [
            {
                'name': 'Mumbai',
                'region': 'Maharashtra',
                'country': 'India',
                'latitude': 19.0760,
                'longitude': 72.8777,
                'description': 'High flood risk'
            },
            {
                'name': 'Guwahati',
                'region': 'Assam',
                'country': 'India',
                'latitude': 26.1445,
                'longitude': 91.7362,
                'description': 'High flood risk – Brahmaputra floods'
            },
            {
                'name': 'Patna',
                'region': 'Bihar',
                'country': 'India',
                'latitude': 25.5941,
                'longitude': 85.1376,
                'description': 'High flood risk – Ganga floods'
            },
            {
                'name': 'Chennai',
                'region': 'Tamil Nadu',
                'country': 'India',
                'latitude': 13.0827,
                'longitude': 80.2707,
                'description': 'Flood-prone during monsoon'
            },
            {
                'name': 'Kolkata',
                'region': 'West Bengal',
                'country': 'India',
                'latitude': 22.5726,
                'longitude': 88.3639,
                'description': 'River + drainage flooding'
            },
            {
                'name': 'Ahmedabad',
                'region': 'Gujarat',
                'country': 'India',
                'latitude': 23.0225,
                'longitude': 72.5714,
                'description': 'Moderate risk'
            },
            {
                'name': 'Bengaluru',
                'region': 'Karnataka',
                'country': 'India',
                'latitude': 12.9716,
                'longitude': 77.5946,
                'description': 'Urban flooding cases'
            },
            {
                'name': 'Jaipur',
                'region': 'Rajasthan',
                'country': 'India',
                'latitude': 26.9124,
                'longitude': 75.7873,
                'description': 'Low flood risk'
            }
        ]

        created_count = 0
        for loc_data in locations_data:
            location, created = Location.objects.get_or_create(
                name=loc_data['name'],
                defaults=loc_data
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created location: {location.name}, {location.region}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Location already exists: {location.name}')
                )

        self.stdout.write(
            self.style.SUCCESS(f'\nSuccessfully seeded {created_count} new locations')
        )
        self.stdout.write(
            self.style.SUCCESS(f'Total active locations: {Location.objects.filter(is_active=True).count()}')
        )