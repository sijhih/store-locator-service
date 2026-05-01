from sqlmodel import Session, select

from app.database import create_db_and_tables, engine
from app.models import Permission, Role, Service, User
from app.security import hash_password


SERVICES = [
    "pharmacy",
    "pickup",
    "returns",
    "optical",
    "photo_printing",
    "gift_wrapping",
    "automotive",
    "garden_center",
]


PERMISSIONS = [
    "store:read",
    "store:create",
    "store:update",
    "store:delete",
    "store:import",
    "user:read",
    "user:create",
    "user:update",
    "user:delete",
]


ROLE_PERMISSIONS = {
    "admin": [
        "store:read",
        "store:create",
        "store:update",
        "store:delete",
        "store:import",
        "user:read",
        "user:create",
        "user:update",
        "user:delete",
    ],
    "marketer": [
        "store:read",
        "store:create",
        "store:update",
        "store:delete",
        "store:import",
    ],
    "viewer": [
        "store:read",
    ],
}


SEED_USERS = [
    {
        "user_id": "U001",
        "email": "admin@test.com",
        "password": "AdminTest123!",
        "role_name": "admin",
    },
    {
        "user_id": "U002",
        "email": "marketer@test.com",
        "password": "MarketerTest123!",
        "role_name": "marketer",
    },
    {
        "user_id": "U003",
        "email": "viewer@test.com",
        "password": "ViewerTest123!",
        "role_name": "viewer",
    },
]


def get_or_create_service(session: Session, name: str) -> Service:
    service = session.exec(select(Service).where(Service.name == name)).first()

    if service:
        return service

    service = Service(name=name)
    session.add(service)
    session.commit()
    session.refresh(service)
    return service


def get_or_create_permission(session: Session, name: str) -> Permission:
    permission = session.exec(select(Permission).where(Permission.name == name)).first()

    if permission:
        return permission

    permission = Permission(name=name)
    session.add(permission)
    session.commit()
    session.refresh(permission)
    return permission


def get_or_create_role(session: Session, name: str) -> Role:
    role = session.exec(select(Role).where(Role.name == name)).first()

    if role:
        return role

    role = Role(name=name)
    session.add(role)
    session.commit()
    session.refresh(role)
    return role


def seed_services(session: Session):
    for service_name in SERVICES:
        get_or_create_service(session, service_name)


def seed_roles_and_permissions(session: Session):
    permission_map = {}

    for permission_name in PERMISSIONS:
        permission = get_or_create_permission(session, permission_name)
        permission_map[permission_name] = permission

    for role_name, permission_names in ROLE_PERMISSIONS.items():
        role = get_or_create_role(session, role_name)

        existing_permission_names = {p.name for p in role.permissions}

        for permission_name in permission_names:
            if permission_name not in existing_permission_names:
                role.permissions.append(permission_map[permission_name])

        session.add(role)

    session.commit()


def seed_users(session: Session):
    for user_data in SEED_USERS:
        existing_user = session.exec(
            select(User).where(User.email == user_data["email"])
        ).first()

        if existing_user:
            continue

        role = session.exec(
            select(Role).where(Role.name == user_data["role_name"])
        ).first()

        if not role:
            raise ValueError(f"Role not found: {user_data['role_name']}")

        user = User(
            user_id=user_data["user_id"],
            email=user_data["email"],
            password_hash=hash_password(user_data["password"]),
            role_id=role.id,
            status="active",
            must_change_password=True,
        )

        session.add(user)

    session.commit()


def seed_all():
    create_db_and_tables()

    with Session(engine) as session:
        seed_services(session)
        seed_roles_and_permissions(session)
        seed_users(session)

    print("Seed completed successfully.")


if __name__ == "__main__":
    seed_all()