import json
import math
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_http_methods
from .models import Route, EditedRouteShape
from .route_geometry import load_shape, shape_file, validate


def points_for(route):
    stops = list(route.route_stops.select_related('stop').order_by('sequence_no'))
    return stops, [[float(s.stop.latitude), float(s.stop.longitude)] for s in stops]


def fingerprint(route, points):
    return shape_file(route.route_code, points).stem


def effective_shape(route, points):
    record = EditedRouteShape.objects.filter(route=route, fingerprint=fingerprint(route, points)).first()
    if record:
        try:
            return validate(record.geometry, points)
        except (ValueError, KeyError, TypeError, IndexError):
            pass
    return load_shape(route.route_code, points)


def authorized(user):
    if not (user.is_active and user.is_staff and (user.is_superuser or user.role == 'ADMIN')):
        raise PermissionDenied


@login_required
@require_http_methods(['GET', 'POST'])
def route_studio(request):
    authorized(request.user)
    if request.method == 'POST':
        if len(request.body) > 2_000_000:
            return JsonResponse({'error': 'Geometry is too large.'}, status=400)
        try:
            payload = json.loads(request.body)
            route_id = int(payload['route'])
            if not isinstance(payload['legs'], list):
                raise ValueError('Invalid legs')
        except (ValueError, TypeError, KeyError):
            return JsonResponse({'error': 'Invalid request.'}, status=400)
        with transaction.atomic():
            route = get_object_or_404(Route.objects.select_for_update(), pk=route_id)
            stops, points = points_for(route)
            if len(points) < 2 or payload.get('fingerprint') != fingerprint(route, points):
                return JsonResponse({'error': 'Stops changed. Reload the editor.'}, status=409)
            current = EditedRouteShape.objects.filter(route=route).first()
            revision = current.updated_at.isoformat() if current else ''
            if payload.get('revision') != revision:
                return JsonResponse({'error': 'Another edit was saved. Reload first.'}, status=409)
            try:
                legs = payload['legs']
                if len(legs) != len(points)-1:
                    raise ValueError('Incorrect number of legs')
                clean = []
                for i, leg in enumerate(legs):
                    if not isinstance(leg, list) or not 2 <= len(leg) <= 10000:
                        raise ValueError('Invalid leg size')
                    coords = []
                    for p in leg:
                        if not isinstance(p, list) or len(p) != 2 or any(type(v) not in (int, float) or not math.isfinite(v) for v in p):
                            raise ValueError('Invalid coordinates')
                        coords.append(p)
                    if coords[0] != points[i] or coords[-1] != points[i+1]:
                        raise ValueError('Stop endpoints must stay fixed')
                    clean.append({'points': coords})
                shape = validate({'source': 'estimated', 'manual': True, 'legs': clean}, points)
            except (ValueError, TypeError, KeyError, IndexError) as exc:
                return JsonResponse({'error': str(exc)}, status=400)
            record, _ = EditedRouteShape.objects.update_or_create(route=route, defaults={
                'fingerprint': fingerprint(route, points), 'geometry': shape, 'updated_by': request.user})
            return JsonResponse({'revision': record.updated_at.isoformat(), 'message': 'Saved to database as unverified geometry.'})
    data = []
    for route in Route.objects.order_by('route_code'):
        stops, points = points_for(route)
        if len(points) < 2:
            continue
        record = EditedRouteShape.objects.filter(route=route).first()
        shape = effective_shape(route, points)
        data.append({'id': route.pk, 'code': route.route_code, 'name': route.route_name,
                     'stops': [s.stop.stop_name for s in stops], 'points': points,
                     'shape': shape, 'fingerprint': fingerprint(route, points),
                     'revision': record.updated_at.isoformat() if record else ''})
    return render(request, 'transit/route_studio.html', {'studio_data': data})
