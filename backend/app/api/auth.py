from fastapi import APIRouter, Request, Response

from app.api.deps import SESSION_COOKIE, AppSettings, CurrentUser, ReadDb
from app.models import User
from app.schemas.auth import LoginRequest, UserOut
from app.schemas.common import error_responses
from app.security.tokens import create_token
from app.services import auth

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/login",
    response_model=UserOut,
    summary="Log in",
    responses=error_responses(401, 422, 429),
)
def login(
    body: LoginRequest, request: Request, response: Response, db: ReadDb, settings: AppSettings
) -> User:
    """Check the credentials and set the session as an HttpOnly cookie."""
    user = auth.login(
        db,
        request.app.state.login_throttle,
        email=body.email,
        password=body.password,
        client=request.client.host if request.client else "unknown",
    )
    response.set_cookie(
        SESSION_COOKIE,
        create_token(user.id, settings),
        max_age=settings.jwt_expire_minutes * 60,
        path="/api",
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
    )
    return user


@router.get(
    "/me", response_model=UserOut, summary="Current officer", responses=error_responses(401)
)
def me(user: CurrentUser) -> User:
    return user


@router.post("/logout", status_code=204, summary="Log out")
def logout(response: Response, settings: AppSettings) -> None:
    """Clear the session cookie. Works even if the session has already expired."""
    response.delete_cookie(
        SESSION_COOKIE,
        path="/api",
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
    )
