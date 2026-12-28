"""Şifre hash'leme, oturum çerezi, istek sınırı ve güvenlik başlıkları."""

from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Cookie, Depends, HTTPException, Response, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User

COOKIE_NAME = "session"
ALGORITHM = "HS256"

limiter = Limiter(key_func=get_remote_address)
hasher = PasswordHasher()
# Kullanıcı yoksa da bir hash doğrulanır. Böylece yanıt süresinden
# hangi kullanıcı adlarının kayıtlı olduğu anlaşılamaz.
DUMMY_HASH = hasher.hash("olmayan-kullanici")


def verify_password(user: User | None, password: str) -> bool:
    try:
        hasher.verify(user.password_hash if user else DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    return user is not None


def start_session(response: Response, user: User) -> None:
    lifetime = timedelta(minutes=settings.session_minutes)
    token = jwt.encode(
        {
            "sub": str(user.id),
            "ver": user.session_version,
            "exp": datetime.now(timezone.utc) + lifetime,
        },
        settings.secret_key,
        algorithm=ALGORITHM,
    )
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(lifetime.total_seconds()),
        httponly=True,  # JavaScript okuyamaz
        samesite="lax",  # başka siteden gelen POST isteklerine eklenmez
        secure=settings.production,
    )


def end_session(response: Response) -> None:
    response.delete_cookie(
        COOKIE_NAME, httponly=True, samesite="lax", secure=settings.production
    )


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    token: Annotated[str | None, Cookie(alias=COOKIE_NAME)] = None,
) -> User:
    error = HTTPException(status.HTTP_401_UNAUTHORIZED, "Giriş yapmanız gerekiyor.")
    if token is None:
        raise error
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub", "ver"]},
        )
        user = db.get(User, int(payload["sub"]))
    except (jwt.InvalidTokenError, ValueError):
        raise error from None
    if user is None or user.session_version != payload["ver"]:
        raise error
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]

SITE_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
)
# Swagger arayüzü dosyalarını CDN'den çeker. Yalnızca lokalde açıktır.
DOCS_CSP = (
    "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "img-src 'self' data: https://fastapi.tiangolo.com; frame-ancestors 'none'"
)


def add_security_headers(path: str, response: Response) -> None:
    headers = response.headers
    headers["Content-Security-Policy"] = DOCS_CSP if path == "/docs" else SITE_CSP
    headers["X-Content-Type-Options"] = "nosniff"
    headers["X-Frame-Options"] = "DENY"
    headers["Referrer-Policy"] = "no-referrer"
    headers["Permissions-Policy"] = "camera=(), geolocation=(), microphone=()"
    headers["Cross-Origin-Opener-Policy"] = "same-origin"
    headers["Cross-Origin-Resource-Policy"] = "same-origin"
    if not path.startswith("/static/"):
        headers["Cache-Control"] = "no-store"
    if settings.production:
        headers["Strict-Transport-Security"] = "max-age=31536000"
