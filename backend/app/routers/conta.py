from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, Response
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.db import Db
from app.models import Endereco, Papel, TokenEmail, Usuario
from app.routers.auth import conferir_senha_nova, usuario_out
from app.schemas import (
    DadosExportados,
    EnderecoIn,
    EnderecoOut,
    ExcluirContaIn,
    ItemExportado,
    Mensagem,
    PerfilIn,
    TrocarSenhaIn,
    UsuarioOut,
)
from app.security import (
    COOKIE_SESSAO,
    UsuarioLogado,
    abrir_sessao,
    apagar_cookie,
    encerrar_sessoes,
    gerar_hash_senha,
    ip_do_cliente,
    lembrar_aparelho,
    limitar,
    limpar_tentativas,
    senha_confere,
)
from app.security import log as seguranca
from app.services import carrinho, email

router = APIRouter(prefix="/conta", tags=["conta"])

MAXIMO_ENDERECOS = 10


@router.put("/perfil")
def atualizar_perfil(dados: PerfilIn, usuario: UsuarioLogado, db: Db) -> UsuarioOut:
    for campo, valor in dados.model_dump().items():
        setattr(usuario, campo, valor)
    db.commit()
    return usuario_out(usuario)


@router.get("/enderecos", response_model=list[EnderecoOut])
def listar_enderecos(usuario: UsuarioLogado) -> list[Endereco]:
    return usuario.enderecos


def _endereco(usuario: Usuario, endereco_id: int) -> Endereco:
    endereco = next((e for e in usuario.enderecos if e.id == endereco_id), None)
    if endereco is None:
        raise HTTPException(404, "Endereço não encontrado.")
    return endereco


@router.post("/enderecos", status_code=201, response_model=EnderecoOut)
def criar_endereco(dados: EnderecoIn, usuario: UsuarioLogado, db: Db) -> Endereco:
    if len(usuario.enderecos) >= MAXIMO_ENDERECOS:
        raise HTTPException(409, f"O limite é de {MAXIMO_ENDERECOS} endereços.")
    endereco = Endereco(**dados.model_dump())
    usuario.enderecos.append(endereco)
    db.commit()
    return endereco


@router.put("/enderecos/{endereco_id}", response_model=EnderecoOut)
def editar_endereco(
    endereco_id: int, dados: EnderecoIn, usuario: UsuarioLogado, db: Db
) -> Endereco:
    endereco = _endereco(usuario, endereco_id)
    for campo, valor in dados.model_dump().items():
        setattr(endereco, campo, valor)
    db.commit()
    return endereco


@router.delete("/enderecos/{endereco_id}", status_code=204)
def excluir_endereco(endereco_id: int, usuario: UsuarioLogado, db: Db) -> None:
    usuario.enderecos.remove(_endereco(usuario, endereco_id))
    db.commit()


def _conferir_senha(db: Session, usuario: Usuario, senha: str, campo: str) -> None:
    limitar(db, "confirmar-senha", str(usuario.id), 8, timedelta(minutes=15))
    if not senha_confere(senha, usuario.senha_hash):
        raise HTTPException(400, f"{campo} incorreta.")
    limpar_tentativas(db, "confirmar-senha", str(usuario.id))


@router.post("/senha")
def trocar_senha(
    dados: TrocarSenhaIn,
    usuario: UsuarioLogado,
    request: Request,
    response: Response,
    db: Db,
    tarefas: BackgroundTasks,
) -> Mensagem:
    if usuario.senha_hash is None:
        raise HTTPException(409, "Sua conta não tem senha. Crie uma em “Esqueci minha senha”.")
    conferir_senha_nova(dados.senha_nova, usuario.email, usuario.papel)
    _conferir_senha(db, usuario, dados.senha_atual, "Senha atual")
    usuario.senha_hash = gerar_hash_senha(dados.senha_nova)
    # Desconecta os outros aparelhos e invalida links de recuperação já enviados.
    encerrar_sessoes(db, usuario.id)
    db.execute(delete(TokenEmail).where(TokenEmail.usuario_id == usuario.id))
    abrir_sessao(db, response, usuario)
    lembrar_aparelho(db, request, response, usuario)
    db.commit()
    seguranca.info("senha_trocada ip=%s usuario=%s", ip_do_cliente(request), usuario.id)
    tarefas.add_task(email.enviar_aviso_senha, usuario.email)
    return Mensagem(mensagem="Senha alterada. Os outros aparelhos foram desconectados.")


@router.get("/dados")
def baixar_dados(
    request: Request, usuario: UsuarioLogado, response: Response, db: Db
) -> DadosExportados:
    response.headers["Content-Disposition"] = 'attachment; filename="meus-dados.json"'
    atual = carrinho.buscar(db, request, usuario)
    return DadosExportados(
        nome=usuario.nome,
        email=usuario.email,
        telefone=usuario.telefone,
        cpf=usuario.cpf,
        conta_criada_em=usuario.criado_em,
        email_confirmado_em=usuario.email_verificado_em,
        entra_com_google=usuario.google_sub is not None,
        enderecos=[EnderecoOut.model_validate(e) for e in usuario.enderecos],
        carrinho=[
            ItemExportado(
                produto=i.variacao.produto.nome, variacao=i.variacao.nome, quantidade=i.quantidade
            )
            for i in (atual.itens if atual else [])
        ],
    )


@router.post("/excluir", status_code=204)
def excluir_conta(
    dados: ExcluirContaIn, usuario: UsuarioLogado, response: Response, db: Db
) -> None:
    """Apaga a conta e, em cascata, sessões, endereços e carrinho."""
    if usuario.papel is Papel.ADMIN:
        raise HTTPException(403, "Contas da administração não são excluídas por aqui.")
    if usuario.senha_hash is not None:
        _conferir_senha(db, usuario, dados.confirmacao, "Senha")
    elif dados.confirmacao.strip().lower() != usuario.email:
        raise HTTPException(400, "Digite o e-mail da sua conta para confirmar.")
    db.execute(delete(Usuario).where(Usuario.id == usuario.id))
    db.commit()
    apagar_cookie(response, COOKIE_SESSAO)
