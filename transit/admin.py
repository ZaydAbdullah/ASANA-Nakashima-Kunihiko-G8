from django.contrib import admin
from .models import Route, Stop, RouteStop, FavoriteRoute, Timetable


class RouteStopInline(admin.TabularInline):
    model = RouteStop
    extra = 1
    autocomplete_fields = ['stop']


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ('route_code', 'route_name', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('route_code', 'route_name')
    inlines = [RouteStopInline]


@admin.register(Stop)
class StopAdmin(admin.ModelAdmin):
    list_display = ('stop_name', 'latitude', 'longitude')
    search_fields = ('stop_name',)


@admin.register(FavoriteRoute)
class FavoriteRouteAdmin(admin.ModelAdmin):
    list_display = ('user', 'route', 'created_at')
    list_filter = ('route',)

@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    list_display = ('route_stop', 'arrival_time', 'departure_time')
    list_filter = ('route_stop__route',)
    search_fields = ('route_stop__stop__stop_name',)