from fastapi import APIRouter, HTTPException

from app.db import Db
from app.models import Endereco, Usuario
from app.routers.auth import usuario_out
from app.schemas import EnderecoIn, EnderecoOut, PerfilIn, UsuarioOut
from app.security import UsuarioLogado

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
