from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q


from .models import Route, Stop, RouteStop, FavoriteRoute
from .forms import RouteSearchForm


MAX_FAVORITES = 10  # BR-06


@login_required
def search_routes(request):
    """Commuter searches routes by code or name. Lists all active routes by default."""
    query = request.GET.get('q', '').strip()
    routes = Route.objects.filter(is_active=True).prefetch_related('route_stops')

    if query:
        routes = routes.filter(
            Q(route_code__icontains=query)
            | Q(route_name__icontains=query)
            | Q(route_stops__stop__stop_name__icontains=query)
        ).distinct()

    form = RouteSearchForm(initial={'q': query})
    return render(request, 'transit/search.html', {
        'form': form,
        'routes': routes,
        'query': query,
        'result_count': routes.count(),
    })


@login_required
def route_detail(request, route_id):
    """Show a route with its ordered stops, next arrival ETAs, and favorite toggle."""
    from datetime import datetime

    route = get_object_or_404(Route, pk=route_id)
    route_stops = route.route_stops.select_related('stop').order_by('sequence_no')
    is_favorited = FavoriteRoute.objects.filter(user=request.user, route=route).exists()

    now = datetime.now().time()
    now_min = now.hour * 60 + now.minute

    stops_with_eta = []
    for rs in route_stops:
        next_slot = rs.timetables.filter(arrival_time__gte=now).order_by('arrival_time').first()
        if next_slot:
            arr_min = next_slot.arrival_time.hour * 60 + next_slot.arrival_time.minute
            minutes_until = arr_min - now_min
            stops_with_eta.append({
                'route_stop': rs,
                'next_arrival': next_slot.arrival_time,
                'minutes_until': minutes_until,
            })
        else:
            stops_with_eta.append({
                'route_stop': rs,
                'next_arrival': None,
                'minutes_until': None,
            })

    return render(request, 'transit/route_detail.html', {
        'route': route,
        'route_stops': route_stops,
        'stops_with_eta': stops_with_eta,
        'is_favorited': is_favorited,
        'now': now,
    })


@login_required
def favorite_toggle(request, route_id):
    """Add or remove a route from the user's favorites."""
    if request.method != 'POST':
        return redirect('transit:route_detail', route_id=route_id)

    route = get_object_or_404(Route, pk=route_id)

    with transaction.atomic():
        # SECURITY: Only operates on request.user's own favorites.
        # Filter always includes user=request.user — cannot touch another user's data.
        existing = FavoriteRoute.objects.select_for_update().filter(
            user=request.user, route=route
        ).first()

        if existing:
            existing.delete()
            messages.success(request, f'Removed {route.route_code} from favorites.')
        else:
            count = FavoriteRoute.objects.select_for_update().filter(
                user=request.user
            ).count()
            if count >= MAX_FAVORITES:
                messages.error(
                    request,
                    f'You can only have {MAX_FAVORITES} favorite routes. Remove one first.'
                )
            else:
                FavoriteRoute.objects.create(user=request.user, route=route)
                messages.success(request, f'Added {route.route_code} to favorites.')

    return redirect('transit:route_detail', route_id=route_id)


@login_required
def favorites_list(request):
    """Show all routes the logged-in user has favorited."""
    favorites = FavoriteRoute.objects.filter(user=request.user).select_related('route').prefetch_related('route__route_stops')  # ← 4 spaces
    return render(request, 'transit/favorites.html', {
        'favorites': favorites,
        'count': favorites.count(),
        'max_favorites': MAX_FAVORITES,
    })