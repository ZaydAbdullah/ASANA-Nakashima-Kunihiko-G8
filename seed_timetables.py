from transit.models import Route, Timetable
from datetime import datetime, timedelta

Timetable.objects.all().delete()
print("Cleared old timetables")

MINUTES_BETWEEN_STOPS = 8
FIRST_DEPARTURE_HOUR = 0
LAST_DEPARTURE_HOUR = 24

to_create = []
for route in Route.objects.all():
    route_stops = list(route.route_stops.order_by('sequence_no'))
    if not route_stops:
        continue

    for dep_hour in range(FIRST_DEPARTURE_HOUR, LAST_DEPARTURE_HOUR):
        for dep_min in (0, 30):
            base_departure = datetime(2024, 1, 1, dep_hour, dep_min)

            for idx, rs in enumerate(route_stops):
                offset = idx * MINUTES_BETWEEN_STOPS
                arrival_dt = base_departure + timedelta(minutes=offset)
                departure_dt = arrival_dt + timedelta(minutes=1)

                to_create.append(Timetable(
                    route_stop=rs,
                    arrival_time=arrival_dt.time(),
                    departure_time=departure_dt.time(),
                ))

print(f"Prepared {len(to_create)} entries")
Timetable.objects.bulk_create(to_create, ignore_conflicts=True)
print(f"Total in DB: {Timetable.objects.count()}")