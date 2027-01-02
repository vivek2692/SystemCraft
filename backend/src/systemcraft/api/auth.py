from fastapi import APIRouter, Request, Response

from systemcraft.api.deps import CurrentUser
from systemcraft.config import get_settings
from systemcraft.db import DbSession
from systemcraft.errors import UnauthorizedError
from systemcraft.schemas.auth import LoginRequest, RegisterRequest, UserOut
from systemcraft.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE_PATH = "/api/v1/auth"


def _set_auth_cookies(response: Response, access: str, refresh: str) -> None:
    s = get_settings()
    common = {"httponly": True, "secure": s.session_cookie_secure, "samesite": "lax"}
    response.set_cookie(
        s.access_cookie_name,
        access,
        max_age=s.access_token_ttl_minutes * 60,
        path="/",
        **common,
    )
    response.set_cookie(
        s.refresh_cookie_name,
        refresh,
        max_age=s.refresh_token_ttl_days * 86400,
        path=REFRESH_COOKIE_PATH,
        **common,
    )


def _clear_auth_cookies(response: Response) -> None:
    s = get_settings()
    response.delete_cookie(s.access_cookie_name, path="/")
    response.delete_cookie(s.refresh_cookie_name, path=REFRESH_COOKIE_PATH)


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterRequest, db: DbSession, response: Response):
    user = auth_service.register_user(db, body)
    _set_auth_cookies(response, *auth_service.issue_tokens(db, user))
    return user


@router.post("/login", response_model=UserOut)
def login(body: LoginRequest, db: DbSession, response: Response):
    user = auth_service.authenticate(db, body)
    _set_auth_cookies(response, *auth_service.issue_tokens(db, user))
    return user


@router.post("/refresh", response_model=UserOut)
def refresh(request: Request, db: DbSession, response: Response):
    raw = request.cookies.get(get_settings().refresh_cookie_name)
    if not raw:
        raise UnauthorizedError("Missing refresh token")
    user, access, new_refresh = auth_service.rotate_refresh_token(db, raw)
    _set_auth_cookies(response, access, new_refresh)
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, db: DbSession, response: Response) -> None:
    raw = request.cookies.get(get_settings().refresh_cookie_name)
    if raw:
        auth_service.revoke_refresh_token(db, raw)
    _clear_auth_cookies(response)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user
