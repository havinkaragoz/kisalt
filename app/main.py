"""Uygulamanın giriş noktası."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from slowapi.errors import RateLimitExceeded
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app import cache
from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import Link
from app.routers import auth, links
from app.security import add_security_headers, limiter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("kisalt")
STATIC = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(engine)  # tablolar yoksa oluşturur
    yield


app = FastAPI(
    title="Kısalt",
    description="Güvenli link kısaltma servisi",
    lifespan=lifespan,
    docs_url=None if settings.production else "/docs",
    openapi_url=None if settings.production else "/openapi.json",
    redoc_url=None,
)
app.state.limiter = limiter


@app.middleware("http")
async def security_headers(request: Request, call_next) -> Response:
    response = await call_next(request)
    add_security_headers(request.url.path, response)
    return response


@app.exception_handler(RateLimitExceeded)
async def too_many_requests(_: Request, __: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        {"detail": "Çok fazla deneme yaptınız. Bir dakika sonra tekrar deneyin."},
        status.HTTP_429_TOO_MANY_REQUESTS,
        headers={"Retry-After": "60"},
    )


@app.exception_handler(RequestValidationError)
async def invalid_input(_: Request, error: RequestValidationError) -> JSONResponse:
    # Varsayılan yanıt gönderilen değeri (şifre dahil) geri yazar; burada yalnızca alan adı döner.
    fields = [str(item["loc"][-1]) for item in error.errors()]
    return JSONResponse({"detail": "Gönderilen bilgi geçersiz.", "fields": fields}, 422)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, error: Exception) -> JSONResponse:
    logger.error("Beklenmeyen hata: %s", request.url.path, exc_info=error)
    response = JSONResponse({"detail": "Bir hata oluştu."}, 500)
    add_security_headers(request.url.path, response)
    return response


app.include_router(auth.router)
app.include_router(links.router)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
def login_page() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/panel", include_in_schema=False)
def panel_page() -> FileResponse:
    return FileResponse(STATIC / "panel.html")


def count_click(code: str) -> None:
    """Yanıt gönderildikten sonra çalışır, kullanıcıyı bekletmez."""
    with SessionLocal() as db:
        result = db.execute(update(Link).where(Link.code == code).values(clicks=Link.clicks + 1))
        db.commit()
    if result.rowcount == 0:  # bu sırada silinmiş
        cache.forget(code)


# Bu rota en sonda kalmalı, yoksa diğer adresleri de kısa kod sanar.
@app.get("/{code}", tags=["yönlendirme"], status_code=status.HTTP_307_TEMPORARY_REDIRECT)
def follow_link(
    code: str, background: BackgroundTasks, db: Annotated[Session, Depends(get_db)]
) -> Response:
    target_url = cache.get_target(code)
    cache_state = "HIT" if target_url else "MISS"
    if target_url is None:
        target_url = db.scalar(select(Link.target_url).where(Link.code == code))
        if target_url is None:
            return FileResponse(STATIC / "404.html", status.HTTP_404_NOT_FOUND)
        cache.set_target(code, target_url)
    background.add_task(count_click, code)
    return RedirectResponse(
        target_url, status.HTTP_307_TEMPORARY_REDIRECT, headers={"X-Cache": cache_state}
    )
