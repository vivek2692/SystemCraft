import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from systemcraft.config import get_settings
from systemcraft.errors import ConflictError, UnauthorizedError
from systemcraft.models import RefreshToken, User
from systemcraft.schemas.auth import LoginRequest, RegisterRequest
from systemcraft.security import (
    create_access_token,
    hash_password,
    hash_token,
    new_refresh_token,
    verify_password,
)

_DUMMY_HASH = hash_password("not-a-real-password")


def register_user(db: Session, data: RegisterRequest) -> User:
    user = User(
        **data.model_dump(exclude={"password"}),
        password_hash=hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("Email is already registered") from None
    return user


def authenticate(db: Session, data: LoginRequest) -> User:
    user = db.scalar(select(User).where(User.email == data.email))
    password_ok = verify_password(
        user.password_hash if user else _DUMMY_HASH, data.password
    )
    if user is None or not password_ok or not user.is_active:
        raise UnauthorizedError("Invalid email or password")
    return user


def issue_tokens(
    db: Session, user: User, family_id: uuid.UUID | None = None
) -> tuple[str, str]:
    settings = get_settings()
    refresh = new_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            family_id=family_id or uuid.uuid4(),
            token_hash=hash_token(refresh),
            expires_at=datetime.now(UTC)
            + timedelta(days=settings.refresh_token_ttl_days),
        )
    )
    db.commit()
    return create_access_token(user.id), refresh


def revoke_family(db: Session, family_id: uuid.UUID) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    db.commit()


def rotate_refresh_token(db: Session, raw_token: str) -> tuple[User, str, str]:
    row = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_token))
    )
    if row is None:
        raise UnauthorizedError("Invalid refresh token")
    if row.revoked_at is not None:
        revoke_family(db, row.family_id)
        raise UnauthorizedError("Invalid refresh token")
    if row.expires_at <= datetime.now(UTC):
        raise UnauthorizedError("Refresh token expired")
    user = db.get(User, row.user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("Invalid refresh token")
    row.revoked_at = datetime.now(UTC)
    access, refresh = issue_tokens(db, user, row.family_id)
    return user, access, refresh


def revoke_refresh_token(db: Session, raw_token: str) -> None:
    row = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_token))
    )
    if row is not None:
        revoke_family(db, row.family_id)
