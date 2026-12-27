from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import Db
from app.models import ConfiguracaoLoja
from app.schemas import (
    ConfiguracaoLojaDados,
    ContatosLoja,
    LinkPagina,
    LojaOut,
    PaginaTexto,
)
from app.security import exigir_admin

router = APIRouter(tags=["loja"])

TITULOS = {
    "privacidade": "Política de privacidade",
    "trocas": "Trocas e devoluções",
    "entrega": "Entrega",
}


def _dados(db: Session) -> ConfiguracaoLojaDados:
    configuracao = db.get(ConfiguracaoLoja, 1)
    if configuracao is None:
        return ConfiguracaoLojaDados()
    return ConfiguracaoLojaDados.model_validate(configuracao)


@router.get("/loja")
def ver_loja(db: Db) -> LojaOut:
    dados = _dados(db)
    contatos = dados.model_dump(include=set(ContatosLoja.model_fields))
    paginas = [LinkPagina(slug=s, titulo=t) for s, t in TITULOS.items() if getattr(dados, s)]
    return LojaOut(**contatos, paginas=paginas)


@router.get("/paginas/{slug}")
def ver_pagina(slug: Literal["privacidade", "trocas", "entrega"], db: Db) -> PaginaTexto:
    texto = getattr(_dados(db), slug)
    if not texto:
        raise HTTPException(404, "Página não encontrada.")
    return PaginaTexto(slug=slug, titulo=TITULOS[slug], texto=texto)


@router.get("/admin/loja", tags=["admin"], dependencies=[Depends(exigir_admin)])
def ver_configuracao(db: Db) -> ConfiguracaoLojaDados:
    return _dados(db)


@router.put("/admin/loja", tags=["admin"], dependencies=[Depends(exigir_admin)])
def salvar_configuracao(dados: ConfiguracaoLojaDados, db: Db) -> ConfiguracaoLojaDados:
    valores = dados.model_dump()
    db.execute(
        insert(ConfiguracaoLoja)
        .values(id=1, **valores)
        .on_conflict_do_update(index_elements=["id"], set_=valores)
    )
    db.commit()
    return dados
