import base64
import hashlib
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import urlencode

import httpx
import jwt

from app.config import obter_config

URL_AUTORIZACAO = "https://accounts.google.com/o/oauth2/v2/auth"
URL_TOKEN = "https://oauth2.googleapis.com/token"  # noqa: S105
URL_CHAVES = "https://www.googleapis.com/oauth2/v3/certs"
EMISSORES = ["https://accounts.google.com", "accounts.google.com"]


class ErroGoogle(Exception):
    pass


@dataclass(frozen=True)
class PerfilGoogle:
    sub: str
    email: str
    nome: str


def url_de_retorno() -> str:
    return f"{obter_config().url_publica}/api/auth/google/callback"


def url_de_autorizacao(state: str, nonce: str, verificador: str) -> str:
    desafio = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest())
    parametros = {
        "client_id": obter_config().google_client_id,
        "redirect_uri": url_de_retorno(),
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "nonce": nonce,
        "code_challenge": desafio.rstrip(b"=").decode(),
        "code_challenge_method": "S256",
        "prompt": "select_account",
    }
    return f"{URL_AUTORIZACAO}?{urlencode(parametros)}"


@lru_cache
def _chaves() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(URL_CHAVES, timeout=10)


def trocar_codigo(codigo: str, verificador: str) -> str:
    config = obter_config()
    try:
        resposta = httpx.post(
            URL_TOKEN,
            data={
                "code": codigo,
                "client_id": config.google_client_id,
                "client_secret": config.google_client_secret,
                "redirect_uri": url_de_retorno(),
                "grant_type": "authorization_code",
                "code_verifier": verificador,
            },
            timeout=15,
        )
        resposta.raise_for_status()
        return resposta.json()["id_token"]
    except (httpx.HTTPError, KeyError, ValueError) as erro:
        raise ErroGoogle("troca de código falhou") from erro


def validar_id_token(id_token: str, nonce: str) -> PerfilGoogle:
    try:
        dados = jwt.decode(
            id_token,
            _chaves().get_signing_key_from_jwt(id_token).key,
            algorithms=["RS256"],
            audience=obter_config().google_client_id,
            issuer=EMISSORES,
            options={"require": ["exp", "iat", "sub", "aud", "iss"]},
            leeway=30,
        )
    except jwt.PyJWTError as erro:
        raise ErroGoogle("id_token inválido") from erro
    if dados.get("nonce") != nonce:
        raise ErroGoogle("nonce não confere")
    if dados.get("email_verified") is not True or not dados.get("email"):
        raise ErroGoogle("e-mail não verificado no Google")
    email = dados["email"].lower()
    return PerfilGoogle(dados["sub"], email, (dados.get("name") or email.split("@")[0])[:120])
