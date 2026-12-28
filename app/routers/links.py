"""Link ekleme, listeleme ve silme. Herkes yalnızca kendi linklerini görür."""

import secrets
import string
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import cache
from app.database import get_db
from app.models import Link
from app.schemas import LinkCreate, LinkOut
from app.security import CurrentUser, limiter

router = APIRouter(prefix="/api/links", tags=["linkler"])

ALPHABET = string.ascii_letters + string.digits
CODE_LENGTH = 7


def generate_code() -> str:
    # random yerine secrets: üretilen kodlar tahmin edilemez.
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


@router.post("", response_model=LinkOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
def create_link(
    request: Request,
    data: LinkCreate,
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> Link:
    user_id = user.id
    # Aynı kod daha önce üretilmişse yenisi denenir.
    for _ in range(5):
        link = Link(code=generate_code(), target_url=str(data.target_url), user_id=user_id)
        db.add(link)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            continue
        return link
    raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Kod üretilemedi, tekrar deneyin.")


@router.get("", response_model=list[LinkOut])
def list_links(user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> list[Link]:
    return list(
        db.scalars(
            select(Link).where(Link.user_id == user.id).order_by(Link.id.desc()).limit(200)
        )
    )


@router.delete("/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_link(link_id: int, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> None:
    # Sahibi değilse "yok" denir; linkin var olduğu bilgisi de sızmaz.
    link = db.scalar(select(Link).where(Link.id == link_id, Link.user_id == user.id))
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Link bulunamadı.")
    code = link.code
    db.delete(link)
    db.commit()
    cache.forget(code)
