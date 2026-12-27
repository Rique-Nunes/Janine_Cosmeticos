from fastapi import APIRouter, Request, Response

from app.db import Db
from app.schemas import CarrinhoAdicionarIn, CarrinhoOut, CarrinhoQuantidadeIn
from app.security import UsuarioOpcional
from app.services import carrinho

router = APIRouter(prefix="/carrinho", tags=["carrinho"])


@router.get("")
def ver(request: Request, usuario: UsuarioOpcional, db: Db) -> CarrinhoOut:
    return carrinho.montar(db, carrinho.buscar(db, request, usuario))


@router.post("/itens", status_code=201)
def adicionar(
    dados: CarrinhoAdicionarIn,
    request: Request,
    response: Response,
    usuario: UsuarioOpcional,
    db: Db,
) -> CarrinhoOut:
    atual = carrinho.adicionar(db, request, response, usuario, dados.variacao_id, dados.quantidade)
    return carrinho.montar(db, atual)


@router.patch("/itens/{item_id}")
def alterar(
    item_id: int, dados: CarrinhoQuantidadeIn, request: Request, usuario: UsuarioOpcional, db: Db
) -> CarrinhoOut:
    return carrinho.montar(db, carrinho.alterar(db, request, usuario, item_id, dados.quantidade))


@router.delete("/itens/{item_id}")
def remover(item_id: int, request: Request, usuario: UsuarioOpcional, db: Db) -> CarrinhoOut:
    return carrinho.montar(db, carrinho.remover(db, request, usuario, item_id))
