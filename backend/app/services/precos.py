"""Regra única de preço, em Python e em SQL.

Vale o preço promocional quando existe; a variação soma seu adicional.
"""

from decimal import Decimal

from sqlalchemy import func, select

from app.models import Produto, Variacao

adicional_minimo = (
    select(func.coalesce(func.min(Variacao.preco_adicional), 0))
    .where(Variacao.produto_id == Produto.id, Variacao.ativa)
    .correlate(Produto)
    .scalar_subquery()
)

# Menor preço pelo qual o produto pode ser comprado. Usado em filtros e ordenação.
preco_vitrine_sql = func.coalesce(Produto.preco_promocional, Produto.preco) + adicional_minimo


def preco_da_variacao(produto: Produto, variacao: Variacao) -> Decimal:
    return (produto.preco_promocional or produto.preco) + variacao.preco_adicional


def preco_original(produto: Produto, variacao: Variacao) -> Decimal | None:
    if produto.preco_promocional is None:
        return None
    return produto.preco + variacao.preco_adicional
