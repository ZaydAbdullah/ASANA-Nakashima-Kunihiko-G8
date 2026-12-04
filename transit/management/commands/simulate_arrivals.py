from datetime import time
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from transit.models import Route, Timetable

class Command(BaseCommand):
    help = 'Generate demonstration schedules for selected routes with no existing timetables.'

    def add_arguments(self, parser):
        parser.add_argument('--routes', nargs='+', default=None)
        parser.add_argument('--interval', type=int, default=15)
        parser.add_argument('--apply', action='store_true')

    @transaction.atomic
    def handle(self, *args, **options):
        interval = options['interval']
        if not 2 <= interval <= 120:
            raise CommandError('Interval must be 2–120 minutes.')
        total = 0
        for code in dict.fromkeys(options['routes'] or Route.objects.filter(is_active=True, description__contains='DEMO ONLY').values_list('route_code', flat=True)):
            route = Route.objects.select_for_update().filter(route_code=code).first()
            if route is None:
                raise CommandError(f'Route {code} not found. Seed it first.')
            stops = list(route.route_stops.order_by('sequence_no'))
            if Timetable.objects.filter(route_stop__route=route).exists():
                self.stdout.write(f'Skip {code}: existing timetables preserved')
                continue
            rows = []
            for start in range(300,1320,interval):
                for index, stop in enumerate(stops):
                    minute = start + index * 8
                    if minute + 1 >= 1440:
                        continue
                    rows.append(Timetable(route_stop=stop, arrival_time=time(*divmod(minute,60)), departure_time=time(*divmod(minute+1,60))))
            if options['apply']:
                Timetable.objects.bulk_create(rows, ignore_conflicts=True)
            total += len(rows)
            self.stdout.write(f'{code}: {len(rows)} simulated timetable entries')
        self.stdout.write(f'{total} planned entries. ' + ('Applied.' if options['apply'] else 'Preview only; use --apply.'))
