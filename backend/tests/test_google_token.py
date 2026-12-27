"""Validação do id_token com uma chave própria no lugar das chaves do Google."""

import time
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.services import google

CHAVE = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OUTRA = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(autouse=True)
def chaves(monkeypatch):
    chave = SimpleNamespace(key=CHAVE.public_key())
    monkeypatch.setattr(
        google, "_chaves", lambda: SimpleNamespace(get_signing_key_from_jwt=lambda t: chave)
    )


def token(assinatura=CHAVE, **mudancas):
    dados = {
        "iss": "https://accounts.google.com",
        "aud": "cliente-teste",
        "sub": "123",
        "email": "Ana@Gmail.com",
        "email_verified": True,
        "nonce": "n",
        "iat": int(time.time()),
        "exp": int(time.time()) + 300,
        **mudancas,
    }
    return jwt.encode(dados, assinatura, algorithm="RS256")


def test_valido():
    assert google.validar_id_token(token(), "n") == google.PerfilGoogle(
        "123", "ana@gmail.com", "ana"
    )


@pytest.mark.parametrize(
    "ruim",
    [
        {"aud": "outro-app"},
        {"iss": "https://mal.com"},
        {"exp": int(time.time()) - 600},
        {"nonce": "outro"},
        {"email_verified": False},
        {"assinatura": OUTRA},
    ],
)
def test_recusado(ruim):
    with pytest.raises(google.ErroGoogle):
        google.validar_id_token(token(**ruim), "n")
