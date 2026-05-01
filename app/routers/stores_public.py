import json

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlmodel import Session, select

from app.database import get_session
from app.models import Store
from app.schemas import StoreSearchRequest, StoreSearchResponse, StoreSearchResult
from app.utils.distance import calculate_bounding_box, calculate_distance_miles
from app.utils.geocoding import geocode_address, geocode_postal_code
from app.utils.hours import is_store_open_now
from app.utils.cache import search_cache
from app.utils.rate_limit import check_rate_limit
from datetime import datetime

router = APIRouter(prefix="/api/stores", tags=["public-stores"])


def resolve_search_location(payload: StoreSearchRequest) -> tuple[float, float, dict]:
    has_coordinates = payload.latitude is not None or payload.longitude is not None
    has_address = payload.address is not None
    has_postal_code = payload.postal_code is not None

    input_count = sum([has_coordinates, has_address, has_postal_code])

    if input_count != 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide exactly one search input: address, postal_code, or latitude+longitude",
        )

    if has_coordinates:
        if payload.latitude is None or payload.longitude is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Both latitude and longitude are required",
            )

        if payload.latitude < -90 or payload.latitude > 90:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="latitude must be between -90 and 90",
            )

        if payload.longitude < -180 or payload.longitude > 180:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="longitude must be between -180 and 180",
            )

        return (
            payload.latitude,
            payload.longitude,
            {
                "type": "coordinates",
                "latitude": payload.latitude,
                "longitude": payload.longitude,
            },
        )

    if has_address:
        coordinates = geocode_address(payload.address)

        if not coordinates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not geocode address",
            )

        return (
            coordinates[0],
            coordinates[1],
            {
                "type": "address",
                "address": payload.address,
                "latitude": coordinates[0],
                "longitude": coordinates[1],
            },
        )

    coordinates = geocode_postal_code(payload.postal_code)

    if not coordinates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not geocode postal_code",
        )

    return (
        coordinates[0],
        coordinates[1],
        {
            "type": "postal_code",
            "postal_code": payload.postal_code,
            "latitude": coordinates[0],
            "longitude": coordinates[1],
        },
    )


def store_to_search_result(
    store: Store,
    distance_miles: float,
    is_open_now: bool,
) -> StoreSearchResult:
    return StoreSearchResult(
        store_id=store.store_id,
        name=store.name,
        store_type=store.store_type,
        status=store.status,
        latitude=store.latitude,
        longitude=store.longitude,
        address_street=store.address_street,
        address_city=store.address_city,
        address_state=store.address_state,
        address_postal_code=store.address_postal_code,
        address_country=store.address_country,
        phone=store.phone,
        services=[service.name for service in store.services],
        hours_mon=store.hours_mon,
        hours_tue=store.hours_tue,
        hours_wed=store.hours_wed,
        hours_thu=store.hours_thu,
        hours_fri=store.hours_fri,
        hours_sat=store.hours_sat,
        hours_sun=store.hours_sun,
        distance_miles=round(distance_miles, 2),
        is_open_now=is_open_now,
    )


# @router.post("/search", response_model=StoreSearchResponse)
# def search_stores(
#     payload: StoreSearchRequest,
#     session: Session = Depends(get_session),
# ):
#     search_lat, search_lon, searched_location = resolve_search_location(payload)

#     min_lat, max_lat, min_lon, max_lon = calculate_bounding_box(
#         search_lat,
#         search_lon,
#         payload.radius_miles,
#     )

#     statement = (
#         select(Store)
#         .where(Store.status == "active")
#         .where(Store.latitude >= min_lat)
#         .where(Store.latitude <= max_lat)
#         .where(Store.longitude >= min_lon)
#         .where(Store.longitude <= max_lon)
#     )

#     if payload.store_types:
#         statement = statement.where(Store.store_type.in_(payload.store_types))

#     candidate_stores = session.exec(statement).all()

#     results: list[StoreSearchResult] = []
#     now = datetime.now()

#     for store in candidate_stores:
#         service_names = {service.name for service in store.services}

#         if payload.services:
#             required_services = set(payload.services)

#             if not required_services.issubset(service_names):
#                 continue

#         distance = calculate_distance_miles(
#             search_lat,
#             search_lon,
#             store.latitude,
#             store.longitude,
#         )

#         if distance > payload.radius_miles:
#             continue

#         open_now = is_store_open_now(store, now)

#         if payload.open_now is True and not open_now:
#             continue

#         results.append(
#             store_to_search_result(
#                 store=store,
#                 distance_miles=distance,
#                 is_open_now=open_now,
#             )
#         )

#     results.sort(key=lambda item: item.distance_miles)

#     return StoreSearchResponse(
#         searched_location=searched_location,
#         applied_filters={
#             "radius_miles": payload.radius_miles,
#             "services": payload.services,
#             "store_types": payload.store_types,
#             "open_now": payload.open_now,
#         },
#         results=results,
#     )

@router.post("/search", response_model=StoreSearchResponse)
def search_stores(
    payload: StoreSearchRequest,
    request: Request,
    session: Session = Depends(get_session),
):
    check_rate_limit(request)

    cache_key = "search:" + json.dumps(
        payload.model_dump(),
        sort_keys=True,
        default=str,
    )

    cached_response = search_cache.get(cache_key)
    if cached_response:
        return cached_response

    search_lat, search_lon, searched_location = resolve_search_location(payload)

    min_lat, max_lat, min_lon, max_lon = calculate_bounding_box(
        search_lat,
        search_lon,
        payload.radius_miles,
    )

    statement = (
        select(Store)
        .where(Store.status == "active")
        .where(Store.latitude >= min_lat)
        .where(Store.latitude <= max_lat)
        .where(Store.longitude >= min_lon)
        .where(Store.longitude <= max_lon)
    )

    if payload.store_types:
        statement = statement.where(Store.store_type.in_(payload.store_types))

    candidate_stores = session.exec(statement).all()

    results: list[StoreSearchResult] = []
    now = datetime.now()

    for store in candidate_stores:
        service_names = {service.name for service in store.services}

        if payload.services:
            required_services = set(payload.services)

            if not required_services.issubset(service_names):
                continue

        distance = calculate_distance_miles(
            search_lat,
            search_lon,
            store.latitude,
            store.longitude,
        )

        if distance > payload.radius_miles:
            continue

        open_now = is_store_open_now(store, now)

        if payload.open_now is True and not open_now:
            continue

        results.append(
            store_to_search_result(
                store=store,
                distance_miles=distance,
                is_open_now=open_now,
            )
        )

    results.sort(key=lambda item: item.distance_miles)

    response = StoreSearchResponse(
        searched_location=searched_location,
        applied_filters={
            "radius_miles": payload.radius_miles,
            "services": payload.services,
            "store_types": payload.store_types,
            "open_now": payload.open_now,
        },
        results=results,
    )

    search_cache.set(cache_key, response, ttl_seconds=5 * 60)

    return response