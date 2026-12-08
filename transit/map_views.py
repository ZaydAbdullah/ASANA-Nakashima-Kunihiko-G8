from datetime import datetime, timedelta, timezone
from django.contrib.auth.decorators import login_required
from django.db.models import Prefetch
from django.shortcuts import render
from django.urls import reverse
from .models import Route, RouteStop
from .route_studio_views import effective_shape

@login_required
def transit_map(request):
    routes = Route.objects.filter(is_active=True).prefetch_related(
        Prefetch('route_stops', queryset=RouteStop.objects.select_related('stop').prefetch_related('timetables').order_by('sequence_no'))
    )
    data = []
    for route in routes:
        stops = list(route.route_stops.all())
        code = route.route_code.upper()
        kind = 'BRT' if code.startswith('CBRT') else 'Bus' if code.startswith(('CIBUS', 'MYBUS')) else 'Jeepney' if code[:1].isdigit() else 'Other'
        data.append({'id': route.pk, 'url': reverse('transit:route_detail', args=[route.pk]), 'code': route.route_code, 'name': route.route_name, 'kind': kind,
                     'stops': [{'name': rs.stop.stop_name, 'lat': float(rs.stop.latitude), 'lng': float(rs.stop.longitude), 'address': rs.stop.address} for rs in stops],
                     'departures': [t.arrival_time.hour*60+t.arrival_time.minute+t.arrival_time.second/60 for t in stops[0].timetables.all()] if stops else []})
        data[-1]['shape'] = effective_shape(route, [[s['lat'], s['lng']] for s in data[-1]['stops']])
    now = datetime.now(timezone(timedelta(hours=8)))
    return render(request, 'transit/map.html', {'map_data': data, 'cebu_seconds': now.hour*3600+now.minute*60+now.second})
