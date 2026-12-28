"""API'ye gelen ve API'den dönen verinin kuralları."""

from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    AnyUrl,
    BaseModel,
    ConfigDict,
    StringConstraints,
    UrlConstraints,
    computed_field,
)

from app.config import settings

Username = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_]{3,30}$", to_lower=True)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]


def reject_credentials(url: AnyUrl) -> AnyUrl:
    # https://banka.com@kotusite.com gibi aldatıcı adresleri engeller.
    if url.username or url.password:
        raise ValueError("Adres kullanıcı bilgisi içeremez.")
    return url


# Yalnızca http ve https. "javascript:" gibi adresler reddedilir.
WebUrl = Annotated[
    AnyUrl,
    UrlConstraints(max_length=2048, allowed_schemes=["http", "https"], host_required=True),
    AfterValidator(reject_credentials),
]


class Credentials(BaseModel):
    username: Username
    password: Password


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    username: str


class LinkCreate(BaseModel):
    target_url: WebUrl


class LinkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    target_url: str
    clicks: int
    created_at: datetime

    @computed_field
    @property
    def short_url(self) -> str:
        return f"{settings.base_url.rstrip('/')}/{self.code}"
