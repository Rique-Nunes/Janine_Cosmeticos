import asyncio
import logging
import re
from contextlib import asynccontextmanager, suppress
from datetime import timedelta

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, text
from sqlalchemy.exc import DataError

from app.config import obter_config
from app.db import Db, SessaoLocal
from app.limites import segundos_de_espera
from app.models import Aparelho, Carrinho, Sessao, Tentativa, TokenEmail
from app.routers import admin, auth, carrinho, catalogo, conta, doisfatores, loja
from app.security import agora
from app.services.carrinho import DURACAO as DURACAO_CARRINHO

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
# O httpx registra cada URL chamada em INFO; não há por que guardar isso.
logging.getLogger("httpx").setLevel(logging.WARNING)


def _sem_query(registro: logging.LogRecord) -> bool:
    """Tira a query do log de acesso: ela traz buscas e o código do login com Google."""
    if isinstance(registro.args, tuple) and len(registro.args) == 5:
        cliente, metodo, caminho, *resto = registro.args
        registro.args = (cliente, metodo, str(caminho).split("?")[0], *resto)
    return True


logging.getLogger("uvicorn.access").addFilter(_sem_query)

config = obter_config()
INTERVALO_LIMPEZA = 6 * 60 * 60
CORPO_MAXIMO = 1024 * 1024
CORPO_MAXIMO_FOTO = 10 * 1024 * 1024
ENVIO_DE_FOTO = re.compile(r"/api/admin/produtos/\d+/imagens")
METODOS_DE_LEITURA = {"GET", "HEAD", "OPTIONS"}


def limpar_expirados() -> None:
    with SessaoLocal() as db:
        db.execute(delete(Sessao).where(Sessao.expira_em < agora()))
        db.execute(delete(Aparelho).where(Aparelho.expira_em < agora()))
        db.execute(delete(TokenEmail).where(TokenEmail.expira_em < agora()))
        db.execute(delete(Tentativa).where(Tentativa.criado_em < agora() - timedelta(days=1)))
        db.execute(
            delete(Carrinho).where(
                Carrinho.usuario_id.is_(None), Carrinho.atualizado_em < agora() - DURACAO_CARRINHO
            )
        )
        db.commit()


async def limpar_periodicamente() -> None:
    while True:
        await asyncio.sleep(INTERVALO_LIMPEZA)
        try:
            await asyncio.to_thread(limpar_expirados)
        except Exception:
            # Uma falha passageira do banco não pode encerrar as próximas limpezas.
            logging.getLogger("janine").exception("Falha ao limpar dados expirados")


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    limpar_expirados()
    limpeza = asyncio.create_task(limpar_periodicamente())
    yield
    limpeza.cancel()
    with suppress(asyncio.CancelledError):
        await limpeza


em_dev = config.ambiente == "desenvolvimento"
ORIGENS_PERMITIDAS = {config.url_publica}
if em_dev:
    if config.url_publica.startswith("http://localhost:"):
        ORIGENS_PERMITIDAS.add(
            config.url_publica.replace("http://localhost:", "http://127.0.0.1:", 1)
        )
    elif config.url_publica.startswith("http://127.0.0.1:"):
        ORIGENS_PERMITIDAS.add(
            config.url_publica.replace("http://127.0.0.1:", "http://localhost:", 1)
        )
app = FastAPI(
    title="Janine Cosméticos",
    lifespan=ciclo_de_vida,
    docs_url="/api/docs" if em_dev else None,
    redoc_url=None,
    openapi_url="/api/openapi.json" if em_dev else None,
)


@app.middleware("http")
async def proteger(request: Request, seguir):
    if espera := segundos_de_espera(request):
        aviso = f"Muitos acessos em pouco tempo. Tente de novo em {espera} s."
        return JSONResponse({"detail": aviso}, 429, headers={"Retry-After": str(espera)})
    if request.method not in METODOS_DE_LEITURA:
        # Navegadores sempre enviam Origin em escritas: outro site não consegue agir pela cliente.
        origem = request.headers.get("origin")
        de_outro_site = request.headers.get("sec-fetch-site") == "cross-site"
        if de_outro_site or (origem is not None and origem not in ORIGENS_PERMITIDAS):
            return JSONResponse({"detail": "Origem não permitida."}, 403)
        tamanho = request.headers.get("content-length")
        if tamanho is None and "transfer-encoding" in request.headers:
            return JSONResponse({"detail": "Informe o tamanho do envio."}, 411)
        foto = ENVIO_DE_FOTO.fullmatch(request.url.path)
        maximo = CORPO_MAXIMO_FOTO if foto else CORPO_MAXIMO
        if tamanho and (not tamanho.isdigit() or int(tamanho) > maximo):
            return JSONResponse({"detail": "Envio grande demais."}, 413)
    resposta = await seguir(request)
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    if request.url.path.startswith("/api/"):
        resposta.headers.setdefault("Cache-Control", "no-store")
        resposta.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    if request.url.path != "/api/docs":
        # Aqui só saem JSON e imagens: nada deve ser executado nem embutido.
        resposta.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    return resposta


@app.exception_handler(RequestValidationError)
async def erro_de_validacao(_: Request, erro: RequestValidationError) -> JSONResponse:
    """Devolve mensagens curtas por campo, sem repetir o que foi enviado (ex.: senhas)."""
    campos: dict[str, str] = {}
    for item in erro.errors():
        campo = ".".join(str(p) for p in item["loc"][1:]) or "geral"
        campos.setdefault(campo, _traduzir(item))
    return JSONResponse({"detail": next(iter(campos.values())), "campos": campos}, 422)


@app.exception_handler(DataError)
async def valor_recusado_pelo_banco(_: Request, __: DataError) -> JSONResponse:
    """Número fora do limite da coluna ou caractere nulo: erro de quem enviou, não do servidor."""
    return JSONResponse({"detail": "Valor inválido."}, 422)


def _traduzir(item: dict) -> str:
    contexto = item.get("ctx", {})
    match item["type"]:
        case "missing":
            return "Campo obrigatório"
        case "string_too_short":
            minimo = contexto["min_length"]
            return "Campo obrigatório" if minimo == 1 else f"Use ao menos {minimo} caracteres"
        case "string_too_long":
            return f"Use no máximo {contexto['max_length']} caracteres"
        case "value_error":
            if "email" in item["loc"]:
                return "E-mail inválido"
            return item["msg"].removeprefix("Value error, ")
        case "greater_than" | "greater_than_equal":
            return "Valor abaixo do permitido"
        case "less_than" | "less_than_equal":
            return "Valor acima do permitido"
    return "Valor inválido"


api = APIRouter(prefix="/api")
for modulo in (auth, catalogo, loja, carrinho, conta, admin, doisfatores):
    api.include_router(modulo.router)


@api.get("/saude", tags=["saúde"])
def saude(db: Db) -> dict[str, str]:
    db.execute(text("select 1"))
    return {"status": "ok"}


app.include_router(api)
config.media_dir.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=config.media_dir), name="media")
