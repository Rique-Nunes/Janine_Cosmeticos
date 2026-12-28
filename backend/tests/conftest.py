import os
import tempfile

# Definido antes de importar a aplicação. Só aceita um banco cujo nome termine em _teste.
URL = os.environ.get(
    "DATABASE_URL_TESTE", "postgresql+psycopg://postgres@127.0.0.1:55432/janine_teste"
)
assert URL.endswith("_teste"), "Os testes apagam o banco: use um nome terminado em _teste"
# Em paralelo, cada processo do pytest-xdist usa o próprio banco (criado se faltar).
BASE = URL
if processo := os.environ.get("PYTEST_XDIST_WORKER"):
    URL = f"{BASE.removesuffix('_teste')}_{processo}_teste"
os.environ.update(
    DATABASE_URL=URL,
    AMBIENTE="desenvolvimento",
    URL_PUBLICA="http://testserver",
    MEDIA_DIR=tempfile.mkdtemp(prefix="janine-media-"),
    RESEND_API_KEY="",
    GOOGLE_CLIENT_ID="cliente-teste",
    GOOGLE_CLIENT_SECRET="segredo-teste",
)

import pytest
from alembic.config import Config as ConfigAlembic
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from alembic import command
from app.cli import criar_admin
from app.db import Base, SessaoLocal, engine
from app.limites import limitador
from app.main import app
from app.services import email

SENHA = "senha-de-teste-123"


@pytest.fixture(scope="session", autouse=True)
def banco():
    if BASE != URL:
        nome = engine.url.database
        with create_engine(BASE, isolation_level="AUTOCOMMIT").connect() as con:
            if not con.scalar(text("select 1 from pg_database where datname = :n"), {"n": nome}):
                con.execute(text(f'create database "{nome}"'))  # noqa: S608
    with engine.begin() as con:
        con.execute(text("drop schema public cascade; create schema public"))
    command.upgrade(ConfigAlembic("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def limpar(banco):
    limitador.limpar()
    yield
    tabelas = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with engine.begin() as con:
        con.execute(text(f"truncate {tabelas} restart identity cascade"))  # noqa: S608


@pytest.fixture
def db():
    with SessaoLocal() as sessao:
        yield sessao


@pytest.fixture
def novo_cliente():
    return lambda: TestClient(app)


@pytest.fixture
def visitante(novo_cliente):
    return novo_cliente()


@pytest.fixture
def admin(novo_cliente):
    criar_admin("Janine", "admin@teste.com", SENHA)
    c = novo_cliente()
    r = c.post("/api/auth/login", json={"email": "admin@teste.com", "senha": SENHA})
    assert r.status_code == 200
    return c


@pytest.fixture
def cliente(novo_cliente):
    c = novo_cliente()
    cadastrar(c, "cliente@teste.com")
    return c


@pytest.fixture
def emails(monkeypatch):
    """Guarda os tokens que seriam enviados por e-mail."""
    enviados = []
    monkeypatch.setattr(
        email, "enviar_redefinicao", lambda d, t: enviados.append(("redefinir", d, t))
    )
    monkeypatch.setattr(
        email, "enviar_verificacao", lambda d, t: enviados.append(("verificar", d, t))
    )
    return enviados


def cadastrar(c, endereco, senha=SENHA):
    r = c.post("/api/auth/cadastro", json={"nome": "Maria", "email": endereco, "senha": senha})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def criar_produto(admin):
    def criar(nome="Batom Líquido", categoria="Maquiagem", variacoes=None, **extra):
        existentes = {c["nome"]: c["id"] for c in admin.get("/api/admin/categorias").json()}
        if categoria not in existentes:
            r = admin.post("/api/admin/categorias", json={"nome": categoria})
            existentes[categoria] = r.json()["id"]
        corpo = {
            "nome": nome,
            "marca": "Marca",
            "categoria_id": existentes[categoria],
            "preco": "40.00",
            "preco_compra": "17.31",
            "variacoes": variacoes or [{"nome": "Único", "estoque_inicial": 5}],
            **extra,
        }
        r = admin.post("/api/admin/produtos", json=corpo)
        assert r.status_code == 201, r.text
        return r.json()

    return criar
