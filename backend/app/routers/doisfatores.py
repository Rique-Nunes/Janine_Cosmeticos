from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.db import Db
from app.routers.conta import conferir_senha
from app.schemas import (
    AtivarDoisFatoresIn,
    CodigosRecuperacao,
    ConfiguracaoDoisFatores,
    DesativarDoisFatoresIn,
    DoisFatoresOut,
    Mensagem,
    SenhaIn,
)
from app.security import (
    Admin,
    abrir_sessao,
    agora,
    encerrar_sessoes,
    exigir_admin,
    ip_do_cliente,
    lembrar_aparelho,
    limitar,
    limpar_tentativas,
)
from app.security import log as seguranca
from app.services import doisfatores

router = APIRouter(
    prefix="/admin/dois-fatores", tags=["admin"], dependencies=[Depends(exigir_admin)]
)


@router.get("")
def situacao(admin: Admin, db: Db) -> DoisFatoresOut:
    return DoisFatoresOut(
        ativo=admin.totp_ativado_em is not None,
        codigos_restantes=doisfatores.codigos_restantes(db, admin),
    )


@router.post("/iniciar")
def iniciar(dados: SenhaIn, admin: Admin, db: Db) -> ConfiguracaoDoisFatores:
    """Cria a chave do aplicativo. O login só muda depois de `ativar`."""
    if admin.totp_ativado_em is not None:
        raise HTTPException(409, "A verificação em duas etapas já está ativa.")
    conferir_senha(db, admin, dados.senha, "Senha")
    admin.totp_segredo = doisfatores.gerar_segredo()
    admin.totp_ultimo = None
    db.commit()
    endereco = doisfatores.endereco_do_segredo(admin.totp_segredo, admin.email)
    return ConfiguracaoDoisFatores(chave=admin.totp_segredo, qr=doisfatores.qr(endereco))


@router.post("/ativar")
def ativar(
    dados: AtivarDoisFatoresIn, admin: Admin, request: Request, response: Response, db: Db
) -> CodigosRecuperacao:
    if admin.totp_ativado_em is not None or admin.totp_segredo is None:
        raise HTTPException(409, "Comece a configuração de novo.")
    limitar(db, "dois-fatores", str(admin.id), 10, timedelta(hours=1))
    if not doisfatores.conferir_codigo(db, admin, dados.codigo):
        raise HTTPException(400, "Código incorreto. Confira a hora do celular e tente o próximo.")
    admin.totp_ativado_em = agora()
    codigos = doisfatores.gerar_codigos(db, admin)
    limpar_tentativas(db, "dois-fatores", str(admin.id))
    # Sessões abertas só com a senha deixam de valer.
    encerrar_sessoes(db, admin.id)
    abrir_sessao(db, response, admin)
    lembrar_aparelho(db, request, response, admin)
    db.commit()
    seguranca.info("dois_fatores_ativado ip=%s usuario=%s", ip_do_cliente(request), admin.id)
    return CodigosRecuperacao(codigos=codigos)


@router.post("/desativar")
def desativar(dados: DesativarDoisFatoresIn, admin: Admin, request: Request, db: Db) -> Mensagem:
    if admin.totp_ativado_em is None:
        raise HTTPException(409, "A verificação em duas etapas não está ativa.")
    conferir_senha(db, admin, dados.senha, "Senha")
    limitar(db, "dois-fatores", str(admin.id), 10, timedelta(hours=1))
    if not doisfatores.segunda_etapa(db, admin, dados.codigo):
        raise HTTPException(400, "Código incorreto.")
    doisfatores.desativar(db, admin)
    limpar_tentativas(db, "dois-fatores", str(admin.id))
    db.commit()
    seguranca.warning("dois_fatores_desativado ip=%s usuario=%s", ip_do_cliente(request), admin.id)
    return Mensagem(mensagem="Verificação em duas etapas desativada.")
