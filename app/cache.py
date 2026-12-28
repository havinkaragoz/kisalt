"""Kısa kod -> uzun adres cache'i. Redis'e geçilirse yalnızca bu dosya değişir."""

from threading import Lock

from cachetools import TTLCache

from app.config import settings

_cache: TTLCache[str, str] = TTLCache(maxsize=settings.cache_size, ttl=settings.cache_seconds)
_lock = Lock()  # TTLCache tek başına thread güvenli değildir


def get_target(code: str) -> str | None:
    if not settings.cache_enabled:
        return None
    with _lock:
        return _cache.get(code)


def set_target(code: str, target_url: str) -> None:
    if settings.cache_enabled:
        with _lock:
            _cache[code] = target_url


def forget(code: str) -> None:
    with _lock:
        _cache.pop(code, None)


def clear() -> None:
    with _lock:
        _cache.clear()
