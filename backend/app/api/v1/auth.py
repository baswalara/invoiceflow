from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel

from app.core.config import Settings, get_settings
from app.core.security import (
    create_session_token,
    require_auth,
    verify_demo_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    password: str


@router.post("/login")
def login(
    body: LoginRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
):
    if not verify_demo_password(body.password, settings):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid demo password.",
        )
    token = create_session_token("demo_reviewer", settings)
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        httponly=True,
        max_age=settings.session_max_age_seconds,
        samesite="none" if settings.is_production else "lax",
        secure=settings.is_production,
        path="/",
    )
    return {"authenticated": True, "actor": "demo_reviewer"}


@router.get("/me")
def me(actor: str = Depends(require_auth)):
    return {"authenticated": True, "actor": actor}


@router.post("/logout")
def logout(response: Response, settings: Settings = Depends(get_settings)):
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        samesite="none" if settings.is_production else "lax",
        secure=settings.is_production,
    )
    return {"authenticated": False}
