from typing import Optional

from app.utils.cache import geocoding_cache


MOCK_GEOCODING = {
    "02114": (42.3611, -71.0689),
    "02101": (42.3700, -71.0260),
    "boston": (42.3601, -71.0589),
    "boston, ma": (42.3601, -71.0589),
}


GEOCODING_TTL_SECONDS = 30 * 24 * 60 * 60


def geocode_address(address: str) -> Optional[tuple[float, float]]:
    key = f"geocode:address:{address.strip().lower()}"

    cached = geocoding_cache.get(key)
    if cached:
        return cached

    lookup_key = address.strip().lower()
    result = MOCK_GEOCODING.get(lookup_key)

    if result:
        geocoding_cache.set(key, result, GEOCODING_TTL_SECONDS)

    return result


def geocode_postal_code(postal_code: str) -> Optional[tuple[float, float]]:
    key = f"geocode:postal:{postal_code.strip()}"

    cached = geocoding_cache.get(key)
    if cached:
        return cached

    lookup_key = postal_code.strip()
    result = MOCK_GEOCODING.get(lookup_key)

    if result:
        geocoding_cache.set(key, result, GEOCODING_TTL_SECONDS)

    return result