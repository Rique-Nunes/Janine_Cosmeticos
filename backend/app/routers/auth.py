import json
import logging
import secrets
from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import obter_config
from app.db import Db
from app.models import Carrinho, Endereco, Papel, Sessao, TipoToken, TokenEmail, Usuario
from app.schemas import (
    CadastroIn,
    EmailIn,
    LoginIn,
    Mensagem,
    OpcoesLogin,
    RedefinirSenhaIn,
    TokenIn,
    UsuarioOut,
)
from app.security import (
    COOKIE_SESSAO,
    UsuarioLogado,
    UsuarioOpcional,
    abrir_sessao,
    agora,
    apagar_cookie,
    aparelho_conhecido,
    consumir_token_email,
    criar_token_email,
    definir_cookie,
    encerrar_sessoes,
    gerar_hash_senha,
    gerar_token,
    hash_token,
    ip_do_cliente,
    lembrar_aparelho,
    limitar,
    limpar_tentativas,
    nome_cookie,
    senha_confere,
)
from app.security import log as seguranca
from app.services import carrinho, doisfatores, email, google
from app.services.senhas import problema_na_senha

router = APIRouter(prefix="/auth", tags=["auth"])
log = logging.getLogger("janine.auth")

COOKIE_GOOGLE = nome_cookie("janine_google", obter_config().cookie_seguro)
QUINZE_MINUTOS = timedelta(minutes=15)
UMA_HORA = timedelta(hours=1)


def usuario_out(usuario: Usuario) -> UsuarioOut:
    return UsuarioOut(
        id=usuario.id,
        nome=usuario.nome,
        email=usuario.email,
        papel=usuario.papel,
        telefone=usuario.telefone,
        cpf=usuario.cpf,
        email_verificado=usuario.email_verificado_em is not None,
        tem_senha=usuario.senha_hash is not None,
    )


def conferir_senha_nova(senha: str, endereco: str, papel: Papel) -> None:
    if problema := problema_na_senha(senha, endereco, papel):
        raise HTTPException(422, problema)


@router.get("/opcoes")
def opcoes() -> OpcoesLogin:
    return OpcoesLogin(google=obter_config().google_ativo)


@router.get("/eu")
def eu(usuario: UsuarioOpcional) -> UsuarioOut | None:
    return usuario_out(usuario) if usuario else None


@router.post("/cadastro", status_code=201)
def cadastrar(
    dados: CadastroIn, request: Request, response: Response, db: Db, tarefas: BackgroundTasks
) -> UsuarioOut:
    conferir_senha_nova(dados.senha, dados.email, Papel.CLIENTE)
    limitar(db, "cadastro-ip", ip_do_cliente(request), 10, UMA_HORA)
    if dados.recado:
        seguranca.warning("cadastro_de_robo ip=%s", ip_do_cliente(request))
        raise HTTPException(400, "Não foi possível criar a conta. Recarregue a página.")
    usuario = Usuario(nome=dados.nome, email=dados.email, senha_hash=gerar_hash_senha(dados.senha))
    db.add(usuario)
    try:
        db.flush()
    except IntegrityError as erro:
        db.rollback()
        raise HTTPException(409, "Já existe uma conta com este e-mail.") from erro
    token = criar_token_email(db, usuario, TipoToken.VERIFICAR_EMAIL)
    carrinho.unir_ao_entrar(db, request, response, usuario)
    abrir_sessao(db, response, usuario)
    lembrar_aparelho(db, request, response, usuario)
    db.commit()
    tarefas.add_task(email.enviar_verificacao, usuario.email, token)
    return usuario_out(usuario)


def _pedir_codigo(aviso: str) -> JSONResponse:
    """O site mostra o campo do código quando recebe este erro."""
    return JSONResponse({"detail": aviso, "campos": {"codigo": aviso}}, 401)


@router.post("/login", response_model=UsuarioOut)
def entrar(
    dados: LoginIn, request: Request, response: Response, db: Db
) -> UsuarioOut | JSONResponse:
    ip = ip_do_cliente(request)
    limitar(db, "login-ip", ip, 50, QUINZE_MINUTOS)
    usuario = db.scalar(select(Usuario).where(Usuario.email == dados.email))
    if aparelho := aparelho_conhecido(db, request, usuario):
        # Quem já entrou neste aparelho não fica de fora por tentativas de terceiros.
        limitar(db, "login-aparelho", aparelho, 8, QUINZE_MINUTOS)
    else:
        limitar(db, "login", f"{ip}:{dados.email}", 8, QUINZE_MINUTOS)
        # Limite por conta, mais alto, contra tentativas vindas de muitos endereços.
        limitar(db, "login-conta", dados.email, 40, UMA_HORA)

    # Devolve a conexão ao banco antes do cálculo da senha, que pode esperar na fila.
    db.commit()
    if not senha_confere(dados.senha, usuario.senha_hash if usuario else None) or (
        not usuario.ativo
    ):
        seguranca.warning("login_recusado ip=%s usuario=%s", ip, usuario.id if usuario else "-")
        raise HTTPException(401, "E-mail ou senha incorretos.")

    if usuario.totp_ativado_em is not None:
        if not dados.codigo:
            return _pedir_codigo("Digite o código do aplicativo autenticador.")
        limitar(db, "dois-fatores", str(usuario.id), 10, UMA_HORA)
        if not doisfatores.segunda_etapa(db, usuario, dados.codigo):
            seguranca.warning("codigo_recusado ip=%s usuario=%s", ip, usuario.id)
            return _pedir_codigo("Código incorreto ou já usado.")
        limpar_tentativas(db, "dois-fatores", str(usuario.id))

    limpar_tentativas(db, "login", f"{ip}:{dados.email}")
    if aparelho:
        limpar_tentativas(db, "login-aparelho", aparelho)
    else:
        # Só zera o limite da conta quem estava sujeito a ele.
        limpar_tentativas(db, "login-conta", dados.email)
    carrinho.unir_ao_entrar(db, request, response, usuario)
    abrir_sessao(db, response, usuario)
    lembrar_aparelho(db, request, response, usuario)
    db.commit()
    if usuario.papel is Papel.ADMIN:
        seguranca.info("login_admin ip=%s usuario=%s", ip, usuario.id)
    return usuario_out(usuario)


@router.post("/logout", status_code=204)
def sair(request: Request, response: Response, db: Db) -> None:
    if token := request.cookies.get(COOKIE_SESSAO):
        db.execute(delete(Sessao).where(Sessao.token_hash == hash_token(token)))
        db.commit()
    apagar_cookie(response, COOKIE_SESSAO)


@router.post("/esqueci-senha")
def esqueci_senha(dados: EmailIn, request: Request, db: Db, tarefas: BackgroundTasks) -> Mensagem:
    limitar(db, "esqueci-ip", ip_do_cliente(request), 20, UMA_HORA)
    limitar(db, "esqueci", dados.email, 3, UMA_HORA)
    usuario = db.scalar(select(Usuario).where(Usuario.email == dados.email, Usuario.ativo))
    if usuario:
        token = criar_token_email(db, usuario, TipoToken.REDEFINIR_SENHA)
        db.commit()
        tarefas.add_task(email.enviar_redefinicao, usuario.email, token)
    # Mesma resposta nos dois casos, para não revelar quem tem conta.
    return Mensagem(mensagem="Se houver uma conta com este e-mail, enviamos um link para ele.")


@router.post("/redefinir-senha")
def redefinir_senha(
    dados: RedefinirSenhaIn, request: Request, db: Db, tarefas: BackgroundTasks
) -> Mensagem:
    usuario = consumir_token_email(db, dados.token, TipoToken.REDEFINIR_SENHA)
    # Se a senha for recusada, nada é gravado e o link continua valendo.
    conferir_senha_nova(dados.senha, usuario.email, usuario.papel)
    usuario.senha_hash = gerar_hash_senha(dados.senha)
    usuario.email_verificado_em = usuario.email_verificado_em or agora()
    encerrar_sessoes(db, usuario.id)
    db.commit()
    seguranca.info("senha_redefinida ip=%s usuario=%s", ip_do_cliente(request), usuario.id)
    tarefas.add_task(email.enviar_aviso_senha, usuario.email)
    return Mensagem(mensagem="Senha alterada. Entre com a senha nova.")


@router.post("/verificar-email")
def verificar_email(dados: TokenIn, db: Db) -> Mensagem:
    usuario = consumir_token_email(db, dados.token, TipoToken.VERIFICAR_EMAIL)
    usuario.email_verificado_em = agora()
    db.commit()
    return Mensagem(mensagem="E-mail confirmado. Obrigada!")


@router.post("/reenviar-verificacao")
def reenviar_verificacao(usuario: UsuarioLogado, db: Db, tarefas: BackgroundTasks) -> Mensagem:
    if usuario.email_verificado_em is None:
        limitar(db, "verificar", usuario.email, 3, UMA_HORA)
        token = criar_token_email(db, usuario, TipoToken.VERIFICAR_EMAIL)
        db.commit()
        tarefas.add_task(email.enviar_verificacao, usuario.email, token)
    return Mensagem(mensagem="Enviamos um novo link para o seu e-mail.")


# Google


def _destino_seguro(caminho: str) -> str:
    """Aceita só caminhos internos, para não virar redirecionamento aberto."""
    valido = (
        caminho.startswith("/")
        and not caminho.startswith("//")
        and "\\" not in caminho
        and caminho.isprintable()
    )
    return caminho if valido else "/"


@router.get("/google/inicio")
def google_inicio(proximo: str = "/") -> RedirectResponse:
    if not obter_config().google_ativo:
        raise HTTPException(404, "Login com Google indisponível.")
    dados = {
        "state": gerar_token(),
        "nonce": gerar_token(),
        "verificador": gerar_token(),
        "proximo": _destino_seguro(proximo),
    }
    resposta = RedirectResponse(
        google.url_de_autorizacao(dados["state"], dados["nonce"], dados["verificador"]), 303
    )
    definir_cookie(resposta, COOKIE_GOOGLE, json.dumps(dados).encode().hex(), timedelta(minutes=10))
    return resposta


def _conta_do_google(db: Session, perfil: google.PerfilGoogle) -> Usuario:
    usuario = db.scalar(select(Usuario).where(Usuario.google_sub == perfil.sub))
    if usuario is None:
        usuario = db.scalar(select(Usuario).where(Usuario.email == perfil.email).with_for_update())
        if usuario is None:
            usuario = Usuario(nome=perfil.nome, email=perfil.email, email_verificado_em=agora())
            db.add(usuario)
        elif usuario.papel is Papel.ADMIN:
            raise google.ErroGoogle("administração não usa login Google")
        elif usuario.google_sub is not None:
            raise google.ErroGoogle("e-mail vinculado a outra conta Google")
        elif usuario.email_verificado_em is None:
            # Ninguém provou ser dono deste e-mail: outra pessoa pode ter criado a conta
            # antes. Descarta tudo o que ela possa ter deixado.
            usuario.nome, usuario.senha_hash = perfil.nome, None
            usuario.cpf = usuario.telefone = None
            usuario.email_verificado_em = agora()
            encerrar_sessoes(db, usuario.id)
            for modelo in (TokenEmail, Endereco, Carrinho):
                db.execute(delete(modelo).where(modelo.usuario_id == usuario.id))
        usuario.google_sub = perfil.sub
        db.flush()
    if usuario.papel is Papel.ADMIN or not usuario.ativo:
        raise google.ErroGoogle("conta não pode entrar pelo Google")
    return usuario


@router.get("/google/callback")
def google_callback(
    request: Request, db: Db, code: str = "", state: str = "", error: str = ""
) -> RedirectResponse:
    base = obter_config().url_publica
    resposta = RedirectResponse(f"{base}/entrar?erro=google", 303)
    apagar_cookie(resposta, COOKIE_GOOGLE)
    try:
        # Cada retorno faz uma chamada ao Google: não pode ser repetido à vontade.
        limitar(db, "google-ip", ip_do_cliente(request), 30, QUINZE_MINUTOS)
        dados = json.loads(bytes.fromhex(request.cookies.get(COOKIE_GOOGLE, "")))
        if error or not code or not secrets.compare_digest(state.encode(), dados["state"].encode()):
            raise google.ErroGoogle("retorno inválido ou cancelado")
        id_token = google.trocar_codigo(code, dados["verificador"])
        usuario = _conta_do_google(db, google.validar_id_token(id_token, dados["nonce"]))
        carrinho.unir_ao_entrar(db, request, resposta, usuario)
        abrir_sessao(db, resposta, usuario)
        db.commit()
    except (
        google.ErroGoogle,
        HTTPException,
        ValueError,
        KeyError,
        TypeError,
        IntegrityError,
    ) as erro:
        db.rollback()
        motivo = str(erro) if isinstance(erro, google.ErroGoogle) else type(erro).__name__
        log.warning("Login Google recusado: %s", motivo)
        resposta_erro = RedirectResponse(f"{base}/entrar?erro=google", 303)
        apagar_cookie(resposta_erro, COOKIE_GOOGLE)
        return resposta_erro

    resposta.headers["location"] = base + _destino_seguro(dados["proximo"])
    return resposta
