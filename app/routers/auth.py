from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.database import get_session
from app.models import RefreshToken, User, Role
from app.schemas import LoginRequest, LogoutRequest, RefreshRequest, TokenResponse
from app.security import (
    create_access_token,
    create_refresh_token,
    hash_token,
    verify_password,
)
from app.config import settings


router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == payload.email)).first()

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not active",
        )

    role = session.exec(select(Role).where(Role.id == user.role_id)).first()

    if not role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="User role not found",
        )

    access_token = create_access_token(
        user_id=user.user_id,
        email=user.email,
        role=role.name,
    )

    refresh_token = create_refresh_token()
    refresh_token_hash = hash_token(refresh_token)

    refresh_token_model = RefreshToken(
        token_hash=refresh_token_hash,
        user_id=user.user_id,
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        revoked=False,
    )

    session.add(refresh_token_model)
    session.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.post("/refresh")
def refresh(payload: RefreshRequest, session: Session = Depends(get_session)):
    refresh_token_hash = hash_token(payload.refresh_token)

    stored_token = session.exec(
        select(RefreshToken).where(RefreshToken.token_hash == refresh_token_hash)
    ).first()

    if not stored_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    if stored_token.revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked",
        )

    expires_at = stored_token.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired",
        )

    user = session.exec(select(User).where(User.user_id == stored_token.user_id)).first()

    if not user or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user",
        )

    role = session.exec(select(Role).where(Role.id == user.role_id)).first()

    if not role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="User role not found",
        )

    new_access_token = create_access_token(
        user_id=user.user_id,
        email=user.email,
        role=role.name,
    )

    return {
        "access_token": new_access_token,
        "token_type": "bearer",
    }

@router.post("/logout")
def logout(payload: LogoutRequest, session: Session = Depends(get_session)):
    refresh_token_hash = hash_token(payload.refresh_token)

    stored_token = session.exec(
        select(RefreshToken).where(RefreshToken.token_hash == refresh_token_hash)
    ).first()

    if not stored_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    stored_token.revoked = True
    session.add(stored_token)
    session.commit()

    return {"message": "Logged out successfully"}