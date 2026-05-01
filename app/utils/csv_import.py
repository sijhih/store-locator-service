import csv
import io
import re
from dataclasses import dataclass

from sqlmodel import Session, select

from app.models import Service, Store
from app.utils.geocoding import geocode_address
from app.utils.hours import validate_hours_value


REQUIRED_HEADERS = [
    "store_id",
    "name",
    "store_type",
    "status",
    "latitude",
    "longitude",
    "address_street",
    "address_city",
    "address_state",
    "address_postal_code",
    "address_country",
    "phone",
    "services",
    "hours_mon",
    "hours_tue",
    "hours_wed",
    "hours_thu",
    "hours_fri",
    "hours_sat",
    "hours_sun",
]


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

STORE_ID_PATTERN = re.compile(r"^S\d{4}$")
STATE_PATTERN = re.compile(r"^[A-Z]{2}$")
ZIP_PATTERN = re.compile(r"^\d{5}$")
COUNTRY_PATTERN = re.compile(r"^[A-Z]{3}$")
PHONE_PATTERN = re.compile(r"^\d{3}-\d{3}-\d{4}$")


@dataclass
class ImportResult:
    total_rows: int
    created: int
    updated: int
    failed: int
    errors: list[dict]


def validate_headers(headers: list[str]):
    if headers != REQUIRED_HEADERS:
        raise ValueError(
            "Invalid CSV headers. Expected exact headers: "
            + ",".join(REQUIRED_HEADERS)
        )


def parse_float(value: str, field_name: str) -> float:
    if value == "":
        raise ValueError(f"{field_name} is required")

    try:
        return float(value)
    except ValueError:
        raise ValueError(f"{field_name} must be a valid number")


def parse_optional_coordinates(row: dict) -> tuple[float, float]:
    lat_raw = row["latitude"].strip()
    lon_raw = row["longitude"].strip()

    if lat_raw and lon_raw:
        latitude = parse_float(lat_raw, "latitude")
        longitude = parse_float(lon_raw, "longitude")

        if not (-90 <= latitude <= 90):
            raise ValueError("latitude must be between -90 and 90")

        if not (-180 <= longitude <= 180):
            raise ValueError("longitude must be between -180 and 180")

        return latitude, longitude

    if lat_raw or lon_raw:
        raise ValueError("latitude and longitude must both be provided or both be empty")

    full_address = (
        f"{row['address_street']}, "
        f"{row['address_city']}, "
        f"{row['address_state']} "
        f"{row['address_postal_code']}, "
        f"{row['address_country']}"
    )

    coordinates = geocode_address(full_address)

    if not coordinates:
        raise ValueError("Could not geocode address with missing coordinates")

    return coordinates


def parse_services(value: str) -> list[str]:
    if not value:
        raise ValueError("services is required")

    service_names = value.split("|")

    if any(not service for service in service_names):
        raise ValueError("services contains empty value")

    invalid_services = set(service_names) - VALID_SERVICES

    if invalid_services:
        raise ValueError(f"Invalid services: {sorted(invalid_services)}")

    return service_names


def validate_row(row: dict) -> dict:
    store_id = row["store_id"].strip()

    if not STORE_ID_PATTERN.match(store_id):
        raise ValueError("store_id must match format S0001")

    name = row["name"].strip()
    if not name:
        raise ValueError("name is required")

    store_type = row["store_type"].strip()
    if store_type not in VALID_STORE_TYPES:
        raise ValueError(f"Invalid store_type: {store_type}")

    status = row["status"].strip()
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status: {status}")

    latitude, longitude = parse_optional_coordinates(row)

    address_street = row["address_street"].strip()
    address_city = row["address_city"].strip()
    address_state = row["address_state"].strip()
    address_postal_code = row["address_postal_code"].strip()
    address_country = row["address_country"].strip()

    if not address_street:
        raise ValueError("address_street is required")

    if not address_city:
        raise ValueError("address_city is required")

    if not STATE_PATTERN.match(address_state):
        raise ValueError("address_state must be two uppercase letters")

    if not ZIP_PATTERN.match(address_postal_code):
        raise ValueError("address_postal_code must be 5 digits")

    if not COUNTRY_PATTERN.match(address_country):
        raise ValueError("address_country must be 3 uppercase letters")

    phone = row["phone"].strip()
    if not PHONE_PATTERN.match(phone):
        raise ValueError("phone must match XXX-XXX-XXXX")

    services = parse_services(row["services"].strip())

    hours = {}
    for field in [
        "hours_mon",
        "hours_tue",
        "hours_wed",
        "hours_thu",
        "hours_fri",
        "hours_sat",
        "hours_sun",
    ]:
        value = row[field].strip()
        if not validate_hours_value(value):
            raise ValueError(f"Invalid {field}: {value}")
        hours[field] = value

    return {
        "store_id": store_id,
        "name": name,
        "store_type": store_type,
        "status": status,
        "latitude": latitude,
        "longitude": longitude,
        "address_street": address_street,
        "address_city": address_city,
        "address_state": address_state,
        "address_postal_code": address_postal_code,
        "address_country": address_country,
        "phone": phone,
        "services": services,
        **hours,
    }


def get_service_models(session: Session, service_names: list[str]) -> list[Service]:
    services = []

    for service_name in service_names:
        service = session.exec(
            select(Service).where(Service.name == service_name)
        ).first()

        if not service:
            raise ValueError(f"Service not found in database: {service_name}")

        services.append(service)

    return services


def upsert_store(session: Session, data: dict) -> str:
    store = session.exec(
        select(Store).where(Store.store_id == data["store_id"])
    ).first()

    service_models = get_service_models(session, data["services"])

    if store:
        store.name = data["name"]
        store.store_type = data["store_type"]
        store.status = data["status"]
        store.latitude = data["latitude"]
        store.longitude = data["longitude"]
        store.address_street = data["address_street"]
        store.address_city = data["address_city"]
        store.address_state = data["address_state"]
        store.address_postal_code = data["address_postal_code"]
        store.address_country = data["address_country"]
        store.phone = data["phone"]
        store.hours_mon = data["hours_mon"]
        store.hours_tue = data["hours_tue"]
        store.hours_wed = data["hours_wed"]
        store.hours_thu = data["hours_thu"]
        store.hours_fri = data["hours_fri"]
        store.hours_sat = data["hours_sat"]
        store.hours_sun = data["hours_sun"]
        store.services = service_models

        session.add(store)
        return "updated"

    store = Store(
        store_id=data["store_id"],
        name=data["name"],
        store_type=data["store_type"],
        status=data["status"],
        latitude=data["latitude"],
        longitude=data["longitude"],
        address_street=data["address_street"],
        address_city=data["address_city"],
        address_state=data["address_state"],
        address_postal_code=data["address_postal_code"],
        address_country=data["address_country"],
        phone=data["phone"],
        hours_mon=data["hours_mon"],
        hours_tue=data["hours_tue"],
        hours_wed=data["hours_wed"],
        hours_thu=data["hours_thu"],
        hours_fri=data["hours_fri"],
        hours_sat=data["hours_sat"],
        hours_sun=data["hours_sun"],
        services=service_models,
    )

    session.add(store)
    return "created"


def import_stores_csv(session: Session, file_content: bytes) -> ImportResult:
    text = file_content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))

    if reader.fieldnames is None:
        raise ValueError("CSV file is empty")

    validate_headers(reader.fieldnames)

    rows = list(reader)

    created = 0
    updated = 0
    errors = []
    validated_rows = []

    for index, row in enumerate(rows, start=2):
        try:
            validated_rows.append(validate_row(row))
        except ValueError as exc:
            errors.append(
                {
                    "row_number": index,
                    "error": str(exc),
                }
            )

    if errors:
        return ImportResult(
            total_rows=len(rows),
            created=0,
            updated=0,
            failed=len(errors),
            errors=errors,
        )

    try:
        for data in validated_rows:
            result = upsert_store(session, data)

            if result == "created":
                created += 1
            else:
                updated += 1

        session.commit()

    except Exception:
        session.rollback()
        raise

    return ImportResult(
        total_rows=len(rows),
        created=created,
        updated=updated,
        failed=0,
        errors=[],
    )