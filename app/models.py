from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, Relationship, SQLModel


class StoreServiceLink(SQLModel, table=True):
    __tablename__ = "store_services"

    store_id: str = Field(foreign_key="stores.store_id", primary_key=True)
    service_id: int = Field(foreign_key="services.id", primary_key=True)


class Store(SQLModel, table=True):
    __tablename__ = "stores"

    store_id: str = Field(primary_key=True, index=True)
    name: str

    store_type: str = Field(index=True)
    status: str = Field(index=True)

    latitude: float = Field(index=True)
    longitude: float = Field(index=True)

    address_street: str
    address_city: str
    address_state: str
    address_postal_code: str = Field(index=True)
    address_country: str

    phone: str

    hours_mon: str
    hours_tue: str
    hours_wed: str
    hours_thu: str
    hours_fri: str
    hours_sat: str
    hours_sun: str

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    services: list["Service"] = Relationship(
        back_populates="stores",
        link_model=StoreServiceLink,
    )


class Service(SQLModel, table=True):
    __tablename__ = "services"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)

    stores: list[Store] = Relationship(
        back_populates="services",
        link_model=StoreServiceLink,
    )


class RolePermissionLink(SQLModel, table=True):
    __tablename__ = "role_permissions"

    role_id: int = Field(foreign_key="roles.id", primary_key=True)
    permission_id: int = Field(foreign_key="permissions.id", primary_key=True)


class Role(SQLModel, table=True):
    __tablename__ = "roles"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)

    users: list["User"] = Relationship(back_populates="role")
    permissions: list["Permission"] = Relationship(
        back_populates="roles",
        link_model=RolePermissionLink,
    )


class Permission(SQLModel, table=True):
    __tablename__ = "permissions"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)

    roles: list[Role] = Relationship(
        back_populates="permissions",
        link_model=RolePermissionLink,
    )


class User(SQLModel, table=True):
    __tablename__ = "users"

    user_id: str = Field(primary_key=True, index=True)
    email: str = Field(unique=True, index=True)
    password_hash: str

    role_id: int = Field(foreign_key="roles.id")
    status: str = Field(default="active", index=True)

    must_change_password: bool = Field(default=True)

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    role: Role = Relationship(back_populates="users")
    refresh_tokens: list["RefreshToken"] = Relationship(back_populates="user")


class RefreshToken(SQLModel, table=True):
    __tablename__ = "refresh_tokens"

    id: Optional[int] = Field(default=None, primary_key=True)

    token_hash: str = Field(unique=True, index=True)
    user_id: str = Field(foreign_key="users.user_id", index=True)

    expires_at: datetime
    revoked: bool = Field(default=False)

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    user: User = Relationship(back_populates="refresh_tokens")