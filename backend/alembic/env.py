from sqlalchemy import create_engine

from alembic import context
from app import models  # noqa: F401  (registra as tabelas)
from app.config import obter_config
from app.db import Base

# Conexão própria: a da aplicação limita o tempo das consultas, e uma migração pode demorar.
with create_engine(obter_config().database_url).connect() as conexao:
    context.configure(connection=conexao, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
