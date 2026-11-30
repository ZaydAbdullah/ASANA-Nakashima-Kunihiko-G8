from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class Route(models.Model):
    route_code = models.CharField(max_length=20, unique=True)
    route_name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['route_code']

    def __str__(self):
        return f"{self.route_code} — {self.route_name}"


class Stop(models.Model):
    stop_name = models.CharField(max_length=150)
    latitude = models.DecimalField(
        max_digits=10, decimal_places=8,
        validators=[MinValueValidator(-90), MaxValueValidator(90)]
    )
    longitude = models.DecimalField(
        max_digits=11, decimal_places=8,
        validators=[MinValueValidator(-180), MaxValueValidator(180)]
    )
    address = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['stop_name']

    def __str__(self):
        return self.stop_name


class RouteStop(models.Model):
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='route_stops')
    stop = models.ForeignKey(Stop, on_delete=models.CASCADE, related_name='stop_routes')
    sequence_no = models.PositiveIntegerField()

    class Meta:
        ordering = ['route', 'sequence_no']
        unique_together = [('route', 'sequence_no')]

    def __str__(self):
        return f"{self.route.route_code} — #{self.sequence_no} {self.stop.stop_name}"


class FavoriteRoute(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favorite_routes'
    )
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = [('user', 'route')]

    def __str__(self):
        return f"{self.user.username} ★ {self.route.route_code}"

class Timetable(models.Model):
    route_stop = models.ForeignKey(
        RouteStop,
        on_delete=models.CASCADE,
        related_name='timetables'
    )
    arrival_time = models.TimeField()
    departure_time = models.TimeField()

    class Meta:
        ordering = ['route_stop', 'arrival_time']
        unique_together = [('route_stop', 'arrival_time')]

    def __str__(self):
        return f"{self.route_stop} @ {self.arrival_time.strftime('%H:%M')}"