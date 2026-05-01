from app.utils.distance import calculate_bounding_box, calculate_distance_miles


def test_calculate_distance_same_point():
    distance = calculate_distance_miles(42.3601, -71.0589, 42.3601, -71.0589)
    assert distance == 0


def test_calculate_distance_boston_to_cambridge():
    distance = calculate_distance_miles(42.3601, -71.0589, 42.3736, -71.1097)

    assert distance > 0
    assert distance < 5


def test_calculate_bounding_box():
    min_lat, max_lat, min_lon, max_lon = calculate_bounding_box(
        42.3601,
        -71.0589,
        10,
    )

    assert min_lat < 42.3601
    assert max_lat > 42.3601
    assert min_lon < -71.0589
    assert max_lon > -71.0589


def test_bounding_box_contains_center():
    min_lat, max_lat, min_lon, max_lon = calculate_bounding_box(
        42.3601,
        -71.0589,
        10,
    )

    assert min_lat <= 42.3601 <= max_lat
    assert min_lon <= -71.0589 <= max_lon