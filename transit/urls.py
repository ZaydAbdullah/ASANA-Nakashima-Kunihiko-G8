from django.urls import path
from . import views
from .map_views import transit_map

app_name = 'transit'

urlpatterns = [
    path('search/', views.search_routes, name='search'),
    path('route/<int:route_id>/', views.route_detail, name='route_detail'),
    path('route/<int:route_id>/favorite/', views.favorite_toggle, name='favorite_toggle'),
    path('favorites/', views.favorites_list, name='favorites'),
    path('map/', transit_map, name='map'),
]