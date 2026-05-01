from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, select

from app.database import get_session
from app.models import Role, User
from app.permissions import require_permission
from app.schemas import UserCreate, UserRead, UserUpdate
from app.security import hash_password


router = APIRouter(prefix="/api/admin/users", tags=["admin-users"])


VALID_USER_STATUSES = {"active", "inactive"}
VALID_ROLE_NAMES = {"admin", "marketer", "viewer"}


class UserListResponse(UserRead):
    pass


def user_to_read(user: User, role_name: str) -> UserRead:
    return UserRead(
        user_id=user.user_id,
        email=user.email,
        role_name=role_name,
        status=user.status,
        must_change_password=user.must_change_password,
    )


def get_role_by_name(session: Session, role_name: str) -> Role:
    if role_name not in VALID_ROLE_NAMES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role_name: {role_name}",
        )

    role = session.exec(select(Role).where(Role.name == role_name)).first()

    if not role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Role not found: {role_name}",
        )

    return role


def get_user_role_name(session: Session, user: User) -> str:
    role = session.exec(select(Role).where(Role.id == user.role_id)).first()

    if not role:
        return "unknown"

    return role.name


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_permission("user:create")),
):
    existing_user_by_id = session.exec(
        select(User).where(User.user_id == payload.user_id)
    ).first()

    if existing_user_by_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User ID already exists",
        )

    existing_user_by_email = session.exec(
        select(User).where(User.email == payload.email)
    ).first()

    if existing_user_by_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already exists",
        )

    role = get_role_by_name(session, payload.role_name)

    user = User(
        user_id=payload.user_id,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role_id=role.id,
        status="active",
        must_change_password=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    return user_to_read(user, role.name)


@router.get("")
def list_users(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
    current_user: User = Depends(require_permission("user:read")),
):
    users = session.exec(select(User).offset(offset).limit(limit)).all()
    total = len(session.exec(select(User)).all())

    results = [
        user_to_read(user, get_user_role_name(session, user))
        for user in users
    ]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "results": results,
    }


@router.put("/{user_id}", response_model=UserRead)
def update_user(
    user_id: str,
    payload: UserUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_permission("user:update")),
):
    user = session.exec(select(User).where(User.user_id == user_id)).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    update_data = payload.model_dump(exclude_unset=True)

    if "status" in update_data:
        if update_data["status"] not in VALID_USER_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {update_data['status']}",
            )

        user.status = update_data["status"]

    if "role_name" in update_data:
        role = get_role_by_name(session, update_data["role_name"])
        user.role_id = role.id

    user.updated_at = datetime.now(timezone.utc)

    session.add(user)
    session.commit()
    session.refresh(user)

    role_name = get_user_role_name(session, user)
    return user_to_read(user, role_name)


@router.delete("/{user_id}")
def delete_user(
    user_id: str,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_permission("user:delete")),
):
    user = session.exec(select(User).where(User.user_id == user_id)).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    user.status = "inactive"
    user.updated_at = datetime.now(timezone.utc)

    session.add(user)
    session.commit()

    return {
        "message": "User deactivated successfully",
        "user_id": user_id,
    }