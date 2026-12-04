from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from transit.models import Route, Stop, RouteStop, Timetable

# Approximate landmark centres for demonstration, NOT surveyed boarding points.
# Existing coordinates are retained. See README for corridor sources.
POINTS = {
 'Urgello':(10.305,123.887), 'Elizabeth Mall':(10.298,123.894),
 'Parkmall':(10.325,123.934), 'Mabolo':(10.319,123.916),
 'Guadalupe':(10.323,123.882), 'Banawa':(10.315,123.879),
 'Alumnos':(10.285,123.878), 'Basak San Nicolas':(10.285,123.876),
 'Bulacao':(10.267,123.847), 'Pardo':(10.280,123.856),
 'Inayawan':(10.263,123.862), 'Labangon':(10.300,123.876),
 'Pit-os':(10.390,123.914), 'Magallanes Street':(10.294,123.901),
 'Cebu Metropolitan Cathedral':(10.296,123.903), 'Opon Public Market':(10.310,123.949),
 'Mandaue Public Market':(10.324,123.937), 'Gaisano Country Mall':(10.340,123.912),
 'Banilad Town Center':(10.344,123.912), 'Cebu Provincial Capitol':(10.316,123.891),
 'Mambaling':(10.288,123.881), 'Il Corso':(10.270,123.879),
 'Apas':(10.338,123.903), 'Escario Street':(10.319,123.896),
 'Cebu Normal University':(10.303,123.894), 'Taboan Public Market':(10.291,123.892),
 'Robinsons Galleria Cebu':(10.307,123.912), 'Cebu Institute of Technology University':(10.295,123.879),
 'Nustar':(10.280,123.890), 'Plaza Housing':(10.346,123.890),
}
A='Ayala Center Cebu'; S='SM City Cebu'; C='Colon Street'; K='Carbon Market'; F='Fuente Osmeña Circle'; J='JY Square Mall (Lahug)'; T='Cebu IT Park Terminal'; B='Cebu South Bus Terminal'; E='SM Seaside City'; N='Cebu North Bus Terminal'; P='Parkmall'; M='Mabolo'; G='Guadalupe'; L='Labangon'; U='Urgello'; H='Cebu Provincial Capitol'; O='Opon Public Market'
# Internal identifiers for bus directions are ASANA codes, not official route numbers.
# All sequences are selected demo waypoints, not complete or certified itineraries.
ROUTES = [
('01C','Urgello / Private - Colon','Jeepney',[U,'Elizabeth Mall',C]),
('01K','Urgello - Parkmall via SM','Jeepney',[U,'Elizabeth Mall',C,S,P]),
('02B','South Bus Terminal - Colon','Jeepney',[B,C,'Pier 1 Cebu']),
('03A','Mabolo - Carbon','Jeepney',[M,C,K]),
('03B','Mabolo - Carbon','Jeepney',[M,C,K]),
('03L','Mabolo - Carbon','Jeepney',[M,C,K]),
('03Q','SM City - Ayala','Jeepney',[S,A]),
('04B','Lahug - Carbon','Jeepney',[J,C,K]),
('04H','Plaza Housing - Carbon','Jeepney',['Plaza Housing',J,H,F,C,K]),
('04L','Lahug - Ayala via SM corridor','Jeepney',[J,A,S]),
('04M','Lahug - Ayala','Jeepney',[J,A]),
('06B','Guadalupe - Carbon','Jeepney',[G,F,C,K]),
('06C','Guadalupe - Carbon','Jeepney',[G,C,K]),
('06H','Guadalupe - SM City','Jeepney',[G,A,S]),
('07B','Banawa - Carbon','Jeepney',['Banawa',H,F,C,K]),
('08F','Alumnos - SM City','Jeepney',['Alumnos',S]),
('08G','Alumnos - Colon','Jeepney',['Alumnos',C]),
('09C','Basak - Colon','Jeepney',['Basak San Nicolas',C]),
('09G','Basak - Magallanes','Jeepney',['Basak San Nicolas',C,'Magallanes Street']),
('10F','Bulacao - Colon','Jeepney',['Bulacao','Pardo',C]),
('10G','Pardo - Magallanes','Jeepney',['Pardo','Magallanes Street']),
('10H','Bulacao - SM City','Jeepney',['Bulacao','Pardo',S]),
('10M','Bulacao - SM City via Colon','Jeepney',['Bulacao',C,S]),
('11A','Inayawan - Colon','Jeepney',['Inayawan',C]),
('12D','Labangon - Colon','Jeepney',[L,C]),
('12G','Labangon - SM City','Jeepney',[L,C,S]),
('12I','Labangon - SM / North Bus Terminal','Jeepney',[L,C,S,N]),
('12L','Labangon - Ayala','Jeepney',[L,A]),
('13B','Talamban - Carbon','Jeepney',['Talamban',K]),
('13C','Talamban - Colon via Banilad','Jeepney',['Talamban','Banilad','Gaisano Country Mall',A,C]),
('13H','Pit-os - Mandaue Public Market','Jeepney',['Pit-os','Mandaue Public Market']),
('14D','Ayala - Colon','Jeepney',[A,C]),
('17B','Apas - Carbon','Jeepney',['Apas',A,F,C,K]),
('17C','Apas - Carbon','Jeepney',['Apas',K]),
('17D','Apas - Carbon via Taboan','Jeepney',['Apas',F,'Taboan Public Market',K]),
('20A','Mandaue - Ayala','Jeepney',['Mandaue Public Market',A]),
('21A','Mandaue - Cathedral','Jeepney',['Mandaue Public Market','Cebu Metropolitan Cathedral']),
('22A','Mandaue - Cathedral','Jeepney',['Mandaue Public Market','Cebu Metropolitan Cathedral']),
('22D','Mandaue - Cathedral','Jeepney',['Mandaue Public Market','Cebu Metropolitan Cathedral']),
('22I','Mandaue - Country Mall','Jeepney',['Mandaue Public Market','Gaisano Country Mall']),
('23D','Parkmall - Opon','Jeepney',[P,O]),
('62B','Pit-os - Carbon','Jeepney',['Pit-os',C,K]),
('CIBUS','IT Park - SM Seaside / Il Corso','City bus',[T,A,'Escario Street',H,F,'Cebu Normal University',B,'Mambaling',E,'Il Corso']),
('MYBUS','SM City - SM Seaside','City bus',[S,E]),
('MYBUS-AIR','SM City - Mactan Airport','Airport bus',[S,'Mactan-Cebu International Airport']),
('MYBUS-FUE','Fuente - SM Seaside','City bus',[F,E]),
('MYBUS-PARK','Parkmall - SM Seaside','City bus',[P,S,E]),
('CBRT-SOUTH','IT Park - Il Corso','BRT',[T,A,H,F,'Cebu Normal University',B,'Cebu Institute of Technology University','Mambaling',E,'Nustar','Il Corso']),
]
# Return directions only for clearly bidirectional bus corridors; not official code labels.
for code,name,mode,stops in list(ROUTES):
    if code in {'CIBUS','MYBUS','MYBUS-AIR','MYBUS-FUE','CBRT-SOUTH'}:
        ROUTES.append((code+'-R',stops[-1]+' - '+stops[0],mode,list(reversed(stops))))

class Command(BaseCommand):
    help='Preview/add Cebu demo routes; optionally repair selected existing routes.'
    def add_arguments(self,p):
        p.add_argument('--apply',action='store_true')
        p.add_argument('--repair',nargs='+',default=[])
    @transaction.atomic
    def handle(self,*args,**o):
        repair=set(o['repair']); known={r[0] for r in ROUTES}
        if repair-known: raise CommandError('Unknown repair codes: '+str(repair-known))
        for code,name,mode,names in ROUTES:
            route=Route.objects.select_for_update().filter(route_code=code).first()
            if route and code not in repair: continue
            desc=f'{mode}. DEMO ONLY: published corridor, selected approximate landmark waypoints, simulated schedules. Not for navigation.'
            self.stdout.write(f'{"Repair" if route else "Add"} {code}: {name} ({len(names)} waypoints)')
            if route:
                self.stdout.write(f'  Replace {route.route_stops.count()} connections and {Timetable.objects.filter(route_stop__route=route).count()} schedules; route ID/favorites retained.')
            if not o['apply']: continue
            stops=[]
            for n in names:
                qs=Stop.objects.filter(stop_name__iexact=n)
                if n==F and not qs.exists(): qs=Stop.objects.filter(stop_name__startswith='Fuente Osme')
                matches=list(qs[:2])
                if len(matches)>1: raise CommandError(f'Ambiguous stop: {n}')
                if matches: stop=matches[0]
                elif n in POINTS:
                    lat,lon=POINTS[n]
                    stop=Stop.objects.create(stop_name=n,latitude=Decimal(str(lat)),longitude=Decimal(str(lon)),address='Metro Cebu (approximate demo waypoint)')
                else: raise CommandError(f'Missing existing stop: {n}')
                stops.append(stop)
            if route:
                current=list(route.route_stops.order_by('sequence_no').values_list('stop_id',flat=True))
                if current!=[s.pk for s in stops]: route.route_stops.all().delete()
                route.route_name=name; route.description=desc; route.save(update_fields=['route_name','description'])
            else: route=Route.objects.create(route_code=code,route_name=name,description=desc)
            if not route.route_stops.exists():
                RouteStop.objects.bulk_create([RouteStop(route=route,stop=s,sequence_no=i) for i,s in enumerate(stops,1)])
        self.stdout.write('Applied. Run simulate_arrivals next.' if o['apply'] else 'Preview only. Use --apply to save.')
