from __future__ import annotations

import hmac
from typing import Optional

from fastapi import Cookie, Depends, HTTPException, status
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.core.config import Settings, get_settings


def _serializer(settings: Settings) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(settings.session_secret, salt="invoiceflow-auth")


def verify_demo_password(candidate: str, settings: Settings) -> bool:
    return hmac.compare_digest(candidate.encode("utf-8"), settings.demo_password.encode("utf-8"))


def create_session_token(actor: str, settings: Settings) -> str:
    return _serializer(settings).dumps({"actor": actor})


def verify_session_token(token: str, settings: Settings) -> Optional[dict]:
    try:
        data = _serializer(settings).loads(token, max_age=settings.session_max_age_seconds)
        if isinstance(data, dict) and isinstance(data.get("actor"), str):
            return data
    except (BadSignature, SignatureExpired):
        return None
    return None


def require_auth(
    session_cookie: Optional[str] = Cookie(default=None, alias="invoiceflow_session"),
    settings: Settings = Depends(get_settings),
) -> str:
    if not session_cookie:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in with the demo password.",
        )
    payload = verify_session_token(session_cookie, settings)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid. Please sign in again.",
        )
    return payload["actor"]
