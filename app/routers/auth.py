"""Kayıt, giriş ve çıkış."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import Credentials, UserOut
from app.security import (
    CurrentUser,
    end_session,
    hasher,
    limiter,
    start_session,
    verify_password,
)

logger = logging.getLogger("kisalt.auth")
router = APIRouter(prefix="/api", tags=["hesap"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register(
    request: Request,
    response: Response,
    data: Credentials,
    db: Annotated[Session, Depends(get_db)],
) -> User:
    user = User(username=data.username, password_hash=hasher.hash(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Bu kullanıcı adı alınmış.") from None
    logger.info("Yeni kullanıcı: %s", user.username)
    start_session(response, user)
    return user


@router.post("/login", response_model=UserOut)
@limiter.limit("5/minute")
def login(
    request: Request,
    response: Response,
    data: Credentials,
    db: Annotated[Session, Depends(get_db)],
) -> User:
    user = db.scalar(select(User).where(User.username == data.username))
    if not verify_password(user, data.password):
        ip = request.client.host if request.client else "?"
        logger.warning("Hatalı giriş: kullanıcı=%s ip=%s", data.username, ip)
        # Kullanıcı adının mı şifrenin mi yanlış olduğu söylenmez.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Kullanıcı adı veya şifre hatalı.")
    start_session(response, user)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response, user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> None:
    user.session_version += 1
    db.commit()
    end_session(response)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> User:
    return user
