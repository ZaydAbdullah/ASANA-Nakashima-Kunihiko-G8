import os
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Prefetch
from transit.models import Route, RouteStop
from transit.route_geometry import load_shape, generate_shape

class Command(BaseCommand):
    help = 'Generate cached estimated road paths using your authorized OSRM endpoint.'

    def add_arguments(self, parser):
        parser.add_argument('--route', help='Route code; omit for all active routes')
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--refresh', action='store_true')

    def handle(self, *args, **options):
        endpoint = os.environ.get('ASANA_ROUTER_URL', '').strip()
        if options['apply'] and not endpoint.startswith(('http://','https://')):
            raise CommandError('Set ASANA_ROUTER_URL to your authorized OSRM server first.')
        qs = Route.objects.filter(is_active=True).prefetch_related(Prefetch('route_stops', queryset=RouteStop.objects.select_related('stop').order_by('sequence_no')))
        if options['route']:
            qs = qs.filter(route_code__iexact=options['route'])
        failures = 0
        for route in qs:
            points = [[float(rs.stop.latitude),float(rs.stop.longitude)] for rs in route.route_stops.all()]
            if len(points)<2:
                self.stdout.write(f'{route.route_code}: fewer than two stops; skipped')
                continue
            cached = load_shape(route.route_code, points)
            if cached and (cached['source']=='verified' or not options['refresh']):
                self.stdout.write(f'{route.route_code}: cached; skipped')
                continue
            if not options['apply']:
                self.stdout.write(f'{route.route_code}: would generate {len(points)-1} road legs')
                continue
            try:
                shape = generate_shape(route.route_code,points,endpoint)
                self.stdout.write(self.style.SUCCESS(f'{route.route_code}: {sum(l["meters"] for l in shape["legs"])/1000:.2f} km estimated'))
            except (OSError,ValueError,KeyError,IndexError,TypeError) as exc:
                failures += 1
                self.stderr.write(f'{route.route_code}: failed ({type(exc).__name__}); previous cache retained')
        if failures:
            raise CommandError(f'{failures} route(s) failed; review stop coordinates or routing server.')
