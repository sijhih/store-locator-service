import math

from geopy.distance import geodesic


def calculate_bounding_box(latitude: float, longitude: float, radius_miles: float):
    latitude_delta = radius_miles / 69.0

    latitude_radians = math.radians(latitude)
    longitude_delta = radius_miles / (69.0 * math.cos(latitude_radians))

    min_lat = latitude - latitude_delta
    max_lat = latitude + latitude_delta
    min_lon = longitude - longitude_delta
    max_lon = longitude + longitude_delta

    return min_lat, max_lat, min_lon, max_lon


def calculate_distance_miles(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> float:
    return geodesic((lat1, lon1), (lat2, lon2)).miles