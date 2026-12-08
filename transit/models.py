from django.db import models
from django.conf import settings
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator,
)


# ==========================================
# TRANSPORTATION ROUTES
# ==========================================

class Route(models.Model):

    route_code = models.CharField(
        max_length=20,
        unique=True
    )

    route_name = models.CharField(max_length=150)

    description = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['route_code']

    def __str__(self):
        return f"{self.route_code} — {self.route_name}"


# ==========================================
# TRANSPORTATION STOPS
# ==========================================

class Stop(models.Model):

    stop_name = models.CharField(max_length=150)

    latitude = models.DecimalField(
        max_digits=10,
        decimal_places=8,
        validators=[
            MinValueValidator(-90),
            MaxValueValidator(90),
        ]
    )

    longitude = models.DecimalField(
        max_digits=11,
        decimal_places=8,
        validators=[
            MinValueValidator(-180),
            MaxValueValidator(180),
        ]
    )

    address = models.CharField(
        max_length=255,
        blank=True
    )

    class Meta:
        ordering = ['stop_name']

    def __str__(self):
        return self.stop_name


# ==========================================
# ROUTE STOP SEQUENCES
# ==========================================

class RouteStop(models.Model):

    route = models.ForeignKey(
        Route,
        on_delete=models.CASCADE,
        related_name='route_stops'
    )

    stop = models.ForeignKey(
        Stop,
        on_delete=models.CASCADE,
        related_name='stop_routes'
    )

    sequence_no = models.PositiveIntegerField()

    class Meta:

        ordering = ['route', 'sequence_no']

        unique_together = [
            ('route', 'sequence_no')
        ]

    def __str__(self):

        return (
            f"{self.route.route_code} — "
            f"#{self.sequence_no} "
            f"{self.stop.stop_name}"
        )


# ==========================================
# FAVORITE ROUTES
# ==========================================

class FavoriteRoute(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favorite_routes'
    )

    route = models.ForeignKey(
        Route,
        on_delete=models.CASCADE,
        related_name='favorited_by'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:

        ordering = ['-created_at']

        unique_together = [
            ('user', 'route')
        ]

    def __str__(self):

        return (
            f"{self.user.username} ★ "
            f"{self.route.route_code}"
        )


# ==========================================
# TRANSPORTATION TIMETABLES
# ==========================================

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

        unique_together = [
            ('route_stop', 'arrival_time')
        ]

    def __str__(self):

        return (
            f"{self.route_stop} @ "
            f"{self.arrival_time.strftime('%H:%M')}"
        )


# ==========================================
# ROUTE STUDIO — EDITED ROUTE GEOMETRY
# ==========================================

class EditedRouteShape(models.Model):

    route = models.OneToOneField(
        Route,
        on_delete=models.CASCADE,
        related_name='edited_shape'
    )

    # Detects changes to route stop coordinates.
    fingerprint = models.CharField(
        max_length=64,
        blank=True,
        default=''
    )

    # Stores manually edited route geometry.
    geometry = models.JSONField(default=dict)

    # Indicates whether the route has been verified.
    is_verified = models.BooleanField(default=False)

    # Records the administrator who last edited the route.
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='edited_route_shapes'
    )

    updated_at = models.DateTimeField(auto_now=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):

        return f"Edited shape — {self.route.route_code}"