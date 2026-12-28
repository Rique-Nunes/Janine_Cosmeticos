from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import obter_config

# Uma consulta presa não pode segurar as conexões da loja.
LIMITES = "-c statement_timeout=15000 -c idle_in_transaction_session_timeout=60000"
engine = create_engine(
    obter_config().database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
    connect_args={"options": LIMITES},
)
SessaoLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


def obter_db() -> Iterator[Session]:
    with SessaoLocal() as db:
        yield db


Db = Annotated[Session, Depends(obter_db)]
