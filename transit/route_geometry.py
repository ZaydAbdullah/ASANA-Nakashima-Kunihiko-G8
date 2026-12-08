"""Offline-generated road shapes; no routing requests during web traffic."""
import hashlib
import json
import math
import os
from pathlib import Path
from urllib.request import Request, urlopen

SHAPES = Path(__file__).resolve().parent / 'route_shapes'


def shape_file(code, points):
    key = json.dumps([code, points], separators=(',', ':'))
    return SHAPES / (hashlib.sha256(key.encode()).hexdigest() + '.json')


def distance(a, b):
    lat1, lat2 = map(math.radians, (a[0], b[0]))
    dlat = lat2-lat1
    dlng = math.radians(b[1]-a[1])
    h = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlng/2)**2
    return 6371000*2*math.asin(min(1, math.sqrt(h)))


def validate(shape, points):
    if shape['source'] not in ('estimated', 'verified') or len(shape['legs']) != len(points)-1:
        raise ValueError('Invalid shape or leg count')
    for i, leg in enumerate(shape['legs']):
        coords = leg['points']
        if len(coords) < 2 or any(len(p) != 2 or not (-90 <= p[0] <= 90 and -180 <= p[1] <= 180) for p in coords):
            raise ValueError('Invalid coordinates')
        if distance(coords[0], points[i]) > 150 or distance(coords[-1], points[i+1]) > 150:
            raise ValueError('Road path is more than 150 m from a stored stop')
        if i and distance(shape['legs'][i-1]['points'][-1], coords[0]) > 25:
            raise ValueError('Disconnected road legs at shared stop')
        leg['meters'] = sum(distance(a,b) for a,b in zip(coords,coords[1:]))
    return shape


def load_shape(code, points):
    if len(points) < 2:
        return None
    try:
        return validate(json.loads(shape_file(code, points).read_text(encoding='utf-8')), points)
    except (OSError, ValueError, TypeError, KeyError, IndexError):
        return None


def generate_shape(code, points, endpoint):
    # Endpoint must be a configured, authorized OSRM-compatible server.
    legs = []
    for a,b in zip(points,points[1:]):
        coordinates = f'{a[1]},{a[0]};{b[1]},{b[0]}'
        url = endpoint.rstrip('/') + '/route/v1/driving/' + coordinates + '?overview=full&geometries=geojson&steps=false'
        request = Request(url, headers={'User-Agent':'ASANA-route-builder/2.0'})
        with urlopen(request, timeout=30) as response:
            payload = json.load(response)
        if payload.get('code') != 'Ok':
            raise ValueError('Router did not return a usable route')
        coords = [[lat,lng] for lng,lat in payload['routes'][0]['geometry']['coordinates']]
        legs.append({'points':coords})
    shape = validate({'source':'estimated','legs':legs},points)
    path = shape_file(code,points)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(shape,separators=(',',':')),encoding='utf-8')
    os.replace(tmp,path)
    return shape
