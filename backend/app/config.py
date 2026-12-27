from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parents[1]


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=RAIZ / ".env", extra="ignore")

    ambiente: Literal["desenvolvimento", "producao"] = "desenvolvimento"
    database_url: str = "postgresql+psycopg://postgres@127.0.0.1:55432/janine"
    url_publica: str = "http://localhost:3000"
    media_dir: Path = Path("media")

    resend_api_key: str = ""
    email_remetente: str = "Janine Cosméticos <onboarding@resend.dev>"

    google_client_id: str = ""
    google_client_secret: str = ""

    @field_validator("url_publica")
    @classmethod
    def sem_barra_final(cls, valor: str) -> str:
        return valor.rstrip("/")

    @field_validator("media_dir")
    @classmethod
    def relativo_ao_backend(cls, valor: Path) -> Path:
        return RAIZ / valor

    @property
    def cookie_seguro(self) -> bool:
        return self.url_publica.startswith("https://")

    @property
    def google_ativo(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret)


@lru_cache
def obter_config() -> Config:
    return Config()
