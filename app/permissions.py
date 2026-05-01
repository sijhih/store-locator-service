from fastapi import Depends, HTTPException, status
from sqlmodel import Session, select

from app.database import get_session
from app.dependencies import get_current_user
from app.models import Permission, Role, RolePermissionLink, User


def get_user_permission_names(user: User, session: Session) -> set[str]:
    role = session.exec(select(Role).where(Role.id == user.role_id)).first()

    if not role:
        return set()

    statement = (
        select(Permission.name)
        .join(RolePermissionLink, RolePermissionLink.permission_id == Permission.id)
        .where(RolePermissionLink.role_id == role.id)
    )

    permissions = session.exec(statement).all()

    return set(permissions)


def require_permission(permission_name: str):
    def dependency(
        current_user: User = Depends(get_current_user),
        session: Session = Depends(get_session),
    ) -> User:
        permission_names = get_user_permission_names(current_user, session)

        if permission_name not in permission_names:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {permission_name}",
            )

        return current_user

    return dependency