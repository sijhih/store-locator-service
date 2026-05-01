from typing import Optional

from pydantic import BaseModel, Field


class StoreBase(BaseModel):
    name: str
    store_type: str
    status: str

    latitude: Optional[float] = None
    longitude: Optional[float] = None

    address_street: str
    address_city: str
    address_state: str
    address_postal_code: str
    address_country: str

    phone: str
    services: list[str]

    hours_mon: str
    hours_tue: str
    hours_wed: str
    hours_thu: str
    hours_fri: str
    hours_sat: str
    hours_sun: str


class StoreCreate(StoreBase):
    store_id: str


class StoreUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    services: Optional[list[str]] = None
    status: Optional[str] = None

    hours_mon: Optional[str] = None
    hours_tue: Optional[str] = None
    hours_wed: Optional[str] = None
    hours_thu: Optional[str] = None
    hours_fri: Optional[str] = None
    hours_sat: Optional[str] = None
    hours_sun: Optional[str] = None


class StoreRead(BaseModel):
    store_id: str
    name: str
    store_type: str
    status: str

    latitude: float
    longitude: float

    address_street: str
    address_city: str
    address_state: str
    address_postal_code: str
    address_country: str

    phone: str
    services: list[str]

    hours_mon: str
    hours_tue: str
    hours_wed: str
    hours_thu: str
    hours_fri: str
    hours_sat: str
    hours_sun: str

class StoreListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    results: list[StoreRead]

class StoreSearchRequest(BaseModel):
    address: Optional[str] = None
    postal_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

    radius_miles: float = Field(default=10, ge=0, le=100)

    services: Optional[list[str]] = None
    store_types: Optional[list[str]] = None
    open_now: Optional[bool] = None


class StoreSearchResult(StoreRead):
    distance_miles: float
    is_open_now: bool


class StoreSearchResponse(BaseModel):
    searched_location: dict
    applied_filters: dict
    results: list[StoreSearchResult]


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class UserCreate(BaseModel):
    user_id: str
    email: str
    password: str
    role_name: str


class UserRead(BaseModel):
    user_id: str
    email: str
    role_name: str
    status: str
    must_change_password: bool


class UserUpdate(BaseModel):
    role_name: Optional[str] = None
    status: Optional[str] = None

class CSVImportError(BaseModel):
    row_number: int
    error: str


class CSVImportResponse(BaseModel):
    total_rows: int
    created: int
    updated: int
    failed: int
    errors: list[CSVImportError]