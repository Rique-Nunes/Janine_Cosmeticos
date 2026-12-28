import hashlib
import ipaddress
import logging
import secrets
from datetime import UTC, datetime, timedelta
from threading import BoundedSemaphore
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Response
from pwdlib import PasswordHash
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session, joinedload

from app.config import obter_config
from app.db import Db
from app.models import Aparelho, Papel, Sessao, Tentativa, TipoToken, TokenEmail, Usuario

# Eventos de segurança: só ação, IP e id da conta. Nunca e-mail, senha ou token.
log = logging.getLogger("janine.seguranca")


def nome_cookie(nome: str, seguro: bool) -> str:
    """O prefixo impede que outro site do mesmo domínio crie ou troque o cookie."""
    return f"__Host-{nome}" if seguro else nome


COOKIE_SESSAO = nome_cookie("janine_sessao", obter_config().cookie_seguro)
COOKIE_APARELHO = nome_cookie("janine_aparelho", obter_config().cookie_seguro)
COOKIE_CARRINHO = nome_cookie("janine_carrinho", obter_config().cookie_seguro)

DURACAO_SESSAO = {Papel.CLIENTE: timedelta(days=30), Papel.ADMIN: timedelta(hours=12)}
DURACAO_APARELHO = timedelta(days=180)
DURACAO_TOKEN = {
    TipoToken.REDEFINIR_SENHA: timedelta(hours=1),
    TipoToken.VERIFICAR_EMAIL: timedelta(days=3),
}

_hasher = PasswordHash.recommended()
# Cada cálculo ocupa 64 MB. Sem esta fila, acessos simultâneos esgotam a memória do servidor.
_vagas_hash = BoundedSemaphore(2)
# Comparado quando o e-mail não existe, para o tempo de resposta não revelar isso.
_HASH_FALSO = _hasher.hash(secrets.token_urlsafe(16))


def agora() -> datetime:
    return datetime.now(UTC)


def gerar_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def gerar_hash_senha(senha: str) -> str:
    with _vagas_hash:
        return _hasher.hash(senha)


def senha_confere(senha: str, hash_salvo: str | None) -> bool:
    with _vagas_hash:
        confere = _hasher.verify(senha, hash_salvo or _HASH_FALSO)
    return confere and hash_salvo is not None


def definir_cookie(resposta: Response, nome: str, valor: str, duracao: timedelta) -> None:
    resposta.set_cookie(
        nome,
        valor,
        max_age=int(duracao.total_seconds()),
        httponly=True,
        secure=obter_config().cookie_seguro,
        samesite="lax",
        path="/",
    )


def apagar_cookie(resposta: Response, nome: str) -> None:
    resposta.delete_cookie(
        nome, httponly=True, secure=obter_config().cookie_seguro, samesite="lax", path="/"
    )


def abrir_sessao(db: Session, resposta: Response, usuario: Usuario) -> None:
    token = gerar_token()
    duracao = DURACAO_SESSAO[usuario.papel]
    db.add(Sessao(token_hash=hash_token(token), usuario_id=usuario.id, expira_em=agora() + duracao))
    definir_cookie(resposta, COOKIE_SESSAO, token, duracao)


def encerrar_sessoes(db: Session, usuario_id: int) -> None:
    """Desconecta a conta em todo lugar e esquece os aparelhos dela."""
    for modelo in (Sessao, Aparelho):
        db.execute(delete(modelo).where(modelo.usuario_id == usuario_id))


def aparelho_conhecido(db: Session, request: Request, usuario: Usuario | None) -> str | None:
    """Hash do aparelho, se ele já entrou nesta conta."""
    token = request.cookies.get(COOKIE_APARELHO)
    if not token or usuario is None:
        return None
    return db.scalar(
        select(Aparelho.token_hash).where(
            Aparelho.token_hash == hash_token(token),
            Aparelho.usuario_id == usuario.id,
            Aparelho.expira_em > agora(),
        )
    )


def lembrar_aparelho(db: Session, request: Request, resposta: Response, usuario: Usuario) -> None:
    if aparelho_conhecido(db, request, usuario):
        return
    token = gerar_token()
    db.add(
        Aparelho(
            token_hash=hash_token(token),
            usuario_id=usuario.id,
            expira_em=agora() + DURACAO_APARELHO,
        )
    )
    definir_cookie(resposta, COOKIE_APARELHO, token, DURACAO_APARELHO)


def usuario_opcional(request: Request, db: Db) -> Usuario | None:
    token = request.cookies.get(COOKIE_SESSAO)
    if not token:
        return None
    sessao = db.scalar(
        select(Sessao)
        .options(joinedload(Sessao.usuario))
        .where(Sessao.token_hash == hash_token(token), Sessao.expira_em > agora())
    )
    return sessao.usuario if sessao and sessao.usuario.ativo else None


UsuarioOpcional = Annotated[Usuario | None, Depends(usuario_opcional)]


def exigir_usuario(usuario: UsuarioOpcional) -> Usuario:
    if usuario is None:
        raise HTTPException(401, "Entre na sua conta para continuar.")
    return usuario


UsuarioLogado = Annotated[Usuario, Depends(exigir_usuario)]


def exigir_admin(usuario: UsuarioLogado) -> Usuario:
    if usuario.papel is not Papel.ADMIN:
        raise HTTPException(403, "Acesso restrito à administração.")
    return usuario


Admin = Annotated[Usuario, Depends(exigir_admin)]


def criar_token_email(db: Session, usuario: Usuario, tipo: TipoToken) -> str:
    """Gera um token de uso único e invalida os anteriores do mesmo tipo."""
    db.execute(
        delete(TokenEmail).where(TokenEmail.usuario_id == usuario.id, TokenEmail.tipo == tipo)
    )
    token = gerar_token()
    db.add(
        TokenEmail(
            token_hash=hash_token(token),
            usuario_id=usuario.id,
            tipo=tipo,
            expira_em=agora() + DURACAO_TOKEN[tipo],
        )
    )
    return token


def consumir_token_email(db: Session, token: str, tipo: TipoToken) -> Usuario:
    usuario_id = db.scalar(
        delete(TokenEmail)
        .where(
            TokenEmail.token_hash == hash_token(token),
            TokenEmail.tipo == tipo,
            TokenEmail.expira_em > agora(),
        )
        .returning(TokenEmail.usuario_id)
    )
    usuario = db.get(Usuario, usuario_id) if usuario_id else None
    if usuario is None or not usuario.ativo:
        raise HTTPException(400, "Este link expirou ou já foi usado. Peça um novo.")
    return usuario


def limitar(db: Session, acao: str, alvo: str, maximo: int, janela: timedelta) -> None:
    """Registra uma tentativa e responde 429 quando o limite da janela é atingido."""
    chave = hash_token(f"{acao}:{alvo}")
    # Serializa tentativas simultâneas da mesma chave; liberado no commit.
    db.execute(text("select pg_advisory_xact_lock(hashtextextended(:c, 0))"), {"c": chave})
    total = db.scalar(
        select(func.count())
        .select_from(Tentativa)
        .where(Tentativa.chave == chave, Tentativa.criado_em > agora() - janela)
    )
    if total >= maximo:
        db.rollback()
        log.warning("limite_atingido acao=%s", acao)
        raise HTTPException(429, "Muitas tentativas. Aguarde alguns minutos e tente de novo.")
    db.add(Tentativa(chave=chave))
    db.commit()


def limpar_tentativas(db: Session, acao: str, alvo: str) -> None:
    db.execute(delete(Tentativa).where(Tentativa.chave == hash_token(f"{acao}:{alvo}")))


def ip_do_cliente(request: Request) -> str:
    """IP usado nos limites. IPv6 é agrupado por /64, a faixa que uma só conexão recebe."""
    if request.client is None:
        return "desconhecido"
    try:
        ip = ipaddress.ip_address(request.client.host)
    except ValueError:
        return request.client.host
    if ip.version == 4:
        return str(ip)
    if ip.ipv4_mapped:
        return str(ip.ipv4_mapped)
    return str(ipaddress.ip_network((ip, 64), strict=False))
