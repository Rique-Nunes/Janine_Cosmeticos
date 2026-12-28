"""Verificação em duas etapas com aplicativo autenticador (TOTP, RFC 6238)."""

import base64
import hashlib
import hmac
import secrets
import time
from urllib.parse import quote, urlencode

import segno
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.orm import Session

from app.models import CodigoRecuperacao, Usuario
from app.security import hash_token

PASSO = 30
QUANTIDADE_DE_CODIGOS = 10
EMISSOR = "Janine Cosméticos"
# Sem 0, 1, I e O, que se confundem no papel.
LETRAS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def gerar_segredo() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode()


def codigo_do_passo(segredo: str, passo: int) -> str:
    resumo = hmac.digest(base64.b32decode(segredo), passo.to_bytes(8), hashlib.sha1)
    inicio = resumo[-1] & 15
    numero = int.from_bytes(resumo[inicio : inicio + 4]) & 0x7FFFFFFF
    return f"{numero % 1_000_000:06d}"


def endereco_do_segredo(segredo: str, email: str) -> str:
    rotulo = quote(f"{EMISSOR}:{email}")
    return f"otpauth://totp/{rotulo}?{urlencode({'secret': segredo, 'issuer': EMISSOR})}"


def qr(endereco: str) -> str:
    return segno.make(endereco, error="m").svg_data_uri(scale=5, border=2, dark="#382820")


def conferir_codigo(db: Session, usuario: Usuario, codigo: str) -> bool:
    """Aceita o código atual e os vizinhos, porque relógios divergem. Cada um vale uma vez."""
    codigo = codigo.replace(" ", "")
    if usuario.totp_segredo is None or not (codigo.isascii() and codigo.isdigit()):
        return False
    agora = int(time.time()) // PASSO
    for passo in (agora - 1, agora, agora + 1):
        if secrets.compare_digest(codigo_do_passo(usuario.totp_segredo, passo), codigo):
            # A condição no próprio UPDATE impede o uso duplo por acessos simultâneos.
            gravado = db.execute(
                update(Usuario)
                .where(
                    Usuario.id == usuario.id,
                    or_(Usuario.totp_ultimo.is_(None), Usuario.totp_ultimo < passo),
                )
                .values(totp_ultimo=passo)
            )
            return gravado.rowcount == 1
    return False


def _hash_recuperacao(codigo: str) -> str:
    return hash_token("".join(c for c in codigo.upper() if c.isalnum()))


def gerar_codigos(db: Session, usuario: Usuario) -> list[str]:
    """Substitui os códigos de recuperação. Só o hash fica no banco."""
    apagar_codigos(db, usuario)
    codigos = []
    for _ in range(QUANTIDADE_DE_CODIGOS):
        letras = "".join(secrets.choice(LETRAS) for _ in range(12))
        codigos.append(f"{letras[:4]}-{letras[4:8]}-{letras[8:]}")
    db.add_all(
        CodigoRecuperacao(usuario_id=usuario.id, codigo_hash=_hash_recuperacao(c)) for c in codigos
    )
    return codigos


def apagar_codigos(db: Session, usuario: Usuario) -> None:
    db.execute(delete(CodigoRecuperacao).where(CodigoRecuperacao.usuario_id == usuario.id))


def codigos_restantes(db: Session, usuario: Usuario) -> int:
    return db.scalar(
        select(func.count())
        .select_from(CodigoRecuperacao)
        .where(CodigoRecuperacao.usuario_id == usuario.id)
    )


def usar_recuperacao(db: Session, usuario: Usuario, codigo: str) -> bool:
    apagado = db.execute(
        delete(CodigoRecuperacao).where(
            CodigoRecuperacao.usuario_id == usuario.id,
            CodigoRecuperacao.codigo_hash == _hash_recuperacao(codigo),
        )
    )
    return apagado.rowcount == 1


def segunda_etapa(db: Session, usuario: Usuario, codigo: str) -> bool:
    return conferir_codigo(db, usuario, codigo) or usar_recuperacao(db, usuario, codigo)


def desativar(db: Session, usuario: Usuario) -> None:
    usuario.totp_segredo = usuario.totp_ultimo = usuario.totp_ativado_em = None
    apagar_codigos(db, usuario)
