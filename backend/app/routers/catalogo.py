from decimal import Decimal
from math import ceil
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session, contains_eager, selectinload

from app.db import Db
from app.models import Categoria, Produto, Variacao
from app.schemas import (
    CategoriaOut,
    Ordenacao,
    PaginaProdutos,
    ProdutoCard,
    ProdutoOut,
    VariacaoOut,
)
from app.services.precos import preco_da_variacao, preco_original, preco_vitrine_sql
from app.services.texto import normalizar

router = APIRouter(tags=["catálogo"])

POR_PAGINA = 12

# Condições para um produto aparecer na loja.
VISIVEL = (
    Produto.ativo,
    Produto.arquivado_em.is_(None),
    Categoria.ativa,
    exists().where(Variacao.produto_id == Produto.id, Variacao.ativa),
)


def _consulta():
    return (
        select(Produto)
        .join(Produto.categoria)
        .where(*VISIVEL)
        .options(
            contains_eager(Produto.categoria),
            selectinload(Produto.imagens),
            selectinload(Produto.variacoes),
        )
    )


def _card(produto: Produto) -> ProdutoCard:
    ativas = [v for v in produto.variacoes if v.ativa]
    menor = min(ativas, key=lambda v: v.preco_adicional)
    return ProdutoCard(
        id=produto.id,
        nome=produto.nome,
        slug=produto.slug,
        marca=produto.marca,
        categoria=produto.categoria.nome,
        imagem=produto.imagens[0].url if produto.imagens else None,
        preco=preco_da_variacao(produto, menor),
        preco_original=preco_original(produto, menor),
        a_partir_de=len({v.preco_adicional for v in ativas}) > 1,
        esgotado=all(v.estoque == 0 for v in ativas),
    )


def _cards(db: Session, consulta) -> list[ProdutoCard]:
    return [_card(p) for p in db.scalars(consulta)]


@router.get("/categorias")
def listar_categorias(db: Db) -> list[CategoriaOut]:
    total = func.count(Produto.id)
    linhas = db.execute(
        select(Categoria, total)
        .join(Produto, Produto.categoria_id == Categoria.id)
        .where(*VISIVEL)
        .group_by(Categoria.id)
        .order_by(Categoria.ordem, Categoria.nome)
    )
    return [
        CategoriaOut.model_validate(c).model_copy(update={"total_produtos": n}) for c, n in linhas
    ]


@router.get("/marcas")
def listar_marcas(db: Db, categoria: str = "") -> list[str]:
    consulta = select(Produto.marca).join(Produto.categoria).where(*VISIVEL)
    if categoria:
        consulta = consulta.where(Categoria.slug == categoria)
    return list(db.scalars(consulta.distinct().order_by(Produto.marca)))


@router.get("/produtos")
def listar_produtos(
    db: Db,
    busca: Annotated[str, Query(max_length=100)] = "",
    categoria: str = "",
    marca: Annotated[list[str] | None, Query(max_length=30)] = None,
    preco_min: Annotated[Decimal | None, Query(ge=0, le=99999999)] = None,
    preco_max: Annotated[Decimal | None, Query(ge=0, le=99999999)] = None,
    ofertas: bool = False,
    destaque: bool = False,
    ordenacao: Ordenacao = "recentes",
    pagina: Annotated[int, Query(ge=1, le=10000)] = 1,
    por_pagina: Annotated[int, Query(ge=1, le=48)] = POR_PAGINA,
) -> PaginaProdutos:
    filtros = []
    for termo in normalizar(busca).split():
        filtros.append(
            or_(
                Produto.busca.contains(termo, autoescape=True),
                Categoria.slug.contains(termo, autoescape=True),
            )
        )
    if categoria:
        filtros.append(Categoria.slug == categoria)
    if marca:
        filtros.append(Produto.marca.in_(marca))
    if preco_min is not None:
        filtros.append(preco_vitrine_sql >= preco_min)
    if preco_max is not None:
        filtros.append(preco_vitrine_sql <= preco_max)
    if ofertas:
        filtros.append(Produto.preco_promocional.is_not(None))
    if destaque:
        filtros.append(Produto.destaque)

    total = db.scalar(
        select(func.count()).select_from(Produto).join(Produto.categoria).where(*VISIVEL, *filtros)
    )
    paginas = max(1, ceil(total / por_pagina))
    pagina = min(pagina, paginas)
    ordem = {
        "recentes": Produto.criado_em.desc(),
        "menor_preco": preco_vitrine_sql.asc(),
        "maior_preco": preco_vitrine_sql.desc(),
        "nome": Produto.nome.asc(),
    }[ordenacao]
    itens = _cards(
        db,
        _consulta()
        .where(*filtros)
        .order_by(ordem, Produto.id.desc())
        .limit(por_pagina)
        .offset((pagina - 1) * por_pagina),
    )
    return PaginaProdutos(itens=itens, total=total, pagina=pagina, paginas=paginas)


@router.get("/produtos/{slug}")
def ver_produto(slug: str, db: Db) -> ProdutoOut:
    produto = db.scalar(_consulta().where(Produto.slug == slug))
    if produto is None:
        raise HTTPException(404, "Produto não encontrado.")
    relacionados = _cards(
        db,
        _consulta()
        .where(Produto.categoria_id == produto.categoria_id, Produto.id != produto.id)
        .order_by(Produto.destaque.desc(), Produto.id.desc())
        .limit(4),
    )
    return ProdutoOut(
        id=produto.id,
        nome=produto.nome,
        slug=produto.slug,
        marca=produto.marca,
        descricao=produto.descricao,
        categoria=CategoriaOut.model_validate(produto.categoria),
        imagens=[i.url for i in produto.imagens],
        variacoes=[
            VariacaoOut(
                id=v.id,
                nome=v.nome,
                cor_hex=v.cor_hex,
                preco=preco_da_variacao(produto, v),
                preco_original=preco_original(produto, v),
                estoque=v.estoque,
            )
            for v in produto.variacoes
            if v.ativa
        ],
        relacionados=relacionados,
    )
