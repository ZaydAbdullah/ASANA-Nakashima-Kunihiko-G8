from django.core.management.base import BaseCommand
from transit.models import Route, Stop, RouteStop, Timetable, FavoriteRoute
class Command(BaseCommand):
    help = 'Read-only transit database audit.'
    def handle(self,*args,**options):
        for model in (Route,Stop,RouteStop,Timetable,FavoriteRoute):
            self.stdout.write(f'{model.__name__}: {model.objects.count()}')
        for r in Route.objects.all():
            self.stdout.write(f'{r.route_code}: {r.route_name}')
            for rs in r.route_stops.select_related('stop'):
                self.stdout.write(f'  {rs.sequence_no}. {rs.stop.stop_name} ({rs.timetables.count()} schedules)')
