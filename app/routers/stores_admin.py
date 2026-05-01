from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status, UploadFile, File
from sqlmodel import Session, select

from app.database import get_session
from app.models import Service, Store, User
from app.permissions import require_permission
from app.schemas import StoreCreate, StoreListResponse, StoreRead, StoreUpdate, CSVImportResponse
from app.utils.geocoding import geocode_address
from app.utils.hours import validate_hours_value
from app.utils.csv_import import import_stores_csv

router = APIRouter(prefix="/api/admin/stores", tags=["admin-stores"])


VALID_STORE_TYPES = {"flagship", "regular", "outlet", "express"}
VALID_STATUSES = {"active", "inactive", "temporarily_closed"}
VALID_SERVICES = {
    "pharmacy",
    "pickup",
    "returns",
    "optical",
    "photo_printing",
    "gift_wrapping",
    "automotive",
    "garden_center",
}


def store_to_read(store: Store) -> StoreRead:
    return StoreRead(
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
    )


def validate_store_type(store_type: str):
    if store_type not in VALID_STORE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid store_type: {store_type}",
        )


def validate_store_status(store_status: str):
    if store_status not in VALID_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status: {store_status}",
        )


def validate_services(service_names: list[str]):
    invalid_services = set(service_names) - VALID_SERVICES

    if invalid_services:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid services: {sorted(invalid_services)}",
        )


def validate_coordinates(latitude: float, longitude: float):
    if latitude < -90 or latitude > 90:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="latitude must be between -90 and 90",
        )

    if longitude < -180 or longitude > 180:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="longitude must be between -180 and 180",
        )


def validate_store_hours(payload):
    hours_values = [
        payload.hours_mon,
        payload.hours_tue,
        payload.hours_wed,
        payload.hours_thu,
        payload.hours_fri,
        payload.hours_sat,
        payload.hours_sun,
    ]

    for value in hours_values:
        if value is not None and not validate_hours_value(value):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid hours value: {value}",
            )


def get_service_models(session: Session, service_names: list[str]) -> list[Service]:
    services = []

    for service_name in service_names:
        service = session.exec(
            select(Service).where(Service.name == service_name)
        ).first()

        if not service:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Service not found: {service_name}",
            )

        services.append(service)

    return services


def auto_geocode_if_needed(payload: StoreCreate) -> tuple[float, float]:
    if payload.latitude is not None and payload.longitude is not None:
        return payload.latitude, payload.longitude

    full_address = (
        f"{payload.address_street}, "
        f"{payload.address_city}, "
        f"{payload.address_state} "
        f"{payload.address_postal_code}, "
        f"{payload.address_country}"
    )

    coordinates = geocode_address(full_address)

    if not coordinates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not geocode address. Please provide latitude and longitude.",
        )

    return coordinates


@router.post("", response_model=StoreRead, status_code=status.HTTP_201_CREATED)
def create_store(
    payload: StoreCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_permission("store:create")),
):
    existing_store = session.exec(
        select(Store).where(Store.store_id == payload.store_id)
    ).first()

    if existing_store:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Store already exists",
        )

    validate_store_type(payload.store_type)
    validate_store_status(payload.status)
    validate_services(payload.services)
    validate_store_hours(payload)

    latitude, longitude = auto_geocode_if_needed(payload)
    validate_coordinates(latitude, longitude)

    service_models = get_service_models(session, payload.services)

    store = Store(
        store_id=payload.store_id,
        name=payload.name,
        store_type=payload.store_type,
        status=payload.status,
        latitude=latitude,
        longitude=longitude,
        address_street=payload.address_street,
        address_city=payload.address_city,
        address_state=payload.address_state,
        address_postal_code=payload.address_postal_code,
        address_country=payload.address_country,
        phone=payload.phone,
        hours_mon=payload.hours_mon,
        hours_tue=payload.hours_tue,
        hours_wed=payload.hours_wed,
        hours_thu=payload.hours_thu,
        hours_fri=payload.hours_fri,
        hours_sat=payload.hours_sat,
        hours_sun=payload.hours_sun,
        services=service_models,
    )

    session.add(store)
    session.commit()
    session.refresh(store)

    return store_to_read(store)


@router.get("", response_model=StoreListResponse)
def list_stores(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
    current_user: User = Depends(require_permission("store:read")),
):
    stores = session.exec(select(Store).offset(offset).limit(limit)).all()
    total = len(session.exec(select(Store)).all())

    return StoreListResponse(
        total=total,
        limit=limit,
        offset=offset,
        results=[store_to_read(store) for store in stores],
    )

@router.post("/import", response_model=CSVImportResponse)
async def import_stores(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(require_permission("store:import")),
):
    if not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only CSV files are allowed",
        )

    file_content = await file.read()

    try:
        result = import_stores_csv(session, file_content)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    return CSVImportResponse(
        total_rows=result.total_rows,
        created=result.created,
        updated=result.updated,
        failed=result.failed,
        errors=result.errors,
    )

@router.get("/{store_id}", response_model=StoreRead)
def get_store(
    store_id: str,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_permission("store:read")),
):
    store = session.exec(select(Store).where(Store.store_id == store_id)).first()

    if not store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store not found",
        )

    return store_to_read(store)


@router.patch("/{store_id}", response_model=StoreRead)
def update_store(
    store_id: str,
    payload: StoreUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_permission("store:update")),
):
    store = session.exec(select(Store).where(Store.store_id == store_id)).first()

    if not store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store not found",
        )

    update_data = payload.model_dump(exclude_unset=True)

    if "status" in update_data:
        validate_store_status(update_data["status"])

    if "services" in update_data:
        validate_services(update_data["services"])
        store.services = get_service_models(session, update_data["services"])

    hour_fields = {
        "hours_mon",
        "hours_tue",
        "hours_wed",
        "hours_thu",
        "hours_fri",
        "hours_sat",
        "hours_sun",
    }

    for field_name, value in update_data.items():
        if field_name == "services":
            continue

        if field_name in hour_fields and not validate_hours_value(value):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid hours value: {value}",
            )

        setattr(store, field_name, value)

    store.updated_at = datetime.now(timezone.utc)

    session.add(store)
    session.commit()
    session.refresh(store)

    return store_to_read(store)


@router.delete("/{store_id}")
def delete_store(
    store_id: str,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_permission("store:delete")),
):
    store = session.exec(select(Store).where(Store.store_id == store_id)).first()

    if not store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store not found",
        )

    store.status = "inactive"
    store.updated_at = datetime.now(timezone.utc)

    session.add(store)
    session.commit()

    return {
        "message": "Store deactivated successfully",
        "store_id": store_id,
    }