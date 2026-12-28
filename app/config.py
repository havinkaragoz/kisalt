"""Uygulama ayarları. Değerler .env dosyasından okunur."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Varsayılan değeri bilerek yok: anahtar tanımlı değilse uygulama açılmaz.
    secret_key: str = Field(min_length=32)
    database_url: str = "sqlite:///./kisalt.db"
    # Kısa linklerin başına gelen adres. Sunucuda alan adıyla değiştirilir.
    base_url: str = "http://localhost:8000"
    # Sunucuda true olur: /docs kapanır.
    production: bool = False
    session_minutes: int = 120
    cache_enabled: bool = True
    cache_size: int = 1000
    cache_seconds: int = 300

    @property
    def https(self) -> bool:
        """Site HTTPS ile mi açılıyor? Çerezin Secure olup olmayacağını belirler."""
        return self.base_url.lower().startswith("https://")


settings = Settings()
