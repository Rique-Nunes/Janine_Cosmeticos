"""Catálogo de exemplo para desenvolvimento: python -m app.seed"""

import sys
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import obter_config
from app.db import SessaoLocal
from app.models import Categoria, Produto, TipoMovimentacao, Usuario, Variacao
from app.services import estoque
from app.services.texto import gerar_slug, normalizar, slug_unico

CATEGORIAS = [
    ("Maquiagem", "Cor, pele e olhos para todos os dias"),
    ("Cabelos", "Limpeza, tratamento e finalização"),
    ("Perfumes", "Body splash e fragrâncias"),
    ("Skincare", "Cuidado diário com a pele"),
    ("Aparelhos", "Secadores, pranchas e modeladores"),
]

# categoria, marca, nome, descrição, preço, promoção, destaque, [(variação, cor, adicional, saldo)]
PRODUTOS = [
    (
        "Maquiagem",
        "Marca Exemplo",
        "Batom Líquido Matte",
        "Cobertura intensa e acabamento aveludado, com secagem rápida.",
        "39.90",
        "29.90",
        True,
        [
            ("Nude", "#C08A74", "0", 14),
            ("Terracota", "#A4513B", "0", 9),
            ("Vinho", "#6B1F2E", "0", 2),
        ],
    ),
    (
        "Maquiagem",
        "Marca Exemplo",
        "Máscara de Cílios Volume",
        "Escova que separa e dá volume sem pesar.",
        "49.90",
        None,
        True,
        [("Preta", "#1B1816", "0", 20)],
    ),
    (
        "Maquiagem",
        "Marca Exemplo",
        "Base Fluida",
        "Cobertura média com acabamento natural.",
        "69.90",
        None,
        False,
        [
            ("Clara 01", "#EBCBB0", "0", 6),
            ("Média 03", "#C99A74", "0", 8),
            ("Escura 05", "#7C4E33", "0", 5),
        ],
    ),
    (
        "Cabelos",
        "Linha Modelo",
        "Máscara de Hidratação",
        "Tratamento semanal para fios secos.",
        "54.90",
        "44.90",
        True,
        [("300 g", None, "0", 12), ("1 kg", None, "60.00", 4)],
    ),
    (
        "Cabelos",
        "Linha Modelo",
        "Shampoo Nutritivo",
        "Limpeza suave para uso diário.",
        "32.90",
        None,
        False,
        [("350 ml", None, "0", 18)],
    ),
    (
        "Cabelos",
        "Linha Modelo",
        "Óleo Finalizador",
        "Brilho e controle do frizz.",
        "42.00",
        None,
        False,
        [("60 ml", None, "0", 0)],
    ),
    (
        "Perfumes",
        "Aroma Teste",
        "Body Splash Floral",
        "Fragrância leve de flores brancas.",
        "59.90",
        None,
        True,
        [("200 ml", None, "0", 15)],
    ),
    (
        "Perfumes",
        "Aroma Teste",
        "Deo Colônia Âmbar",
        "Notas quentes de âmbar e baunilha.",
        "129.90",
        "109.90",
        False,
        [("50 ml", None, "0", 7), ("100 ml", None, "50.00", 3)],
    ),
    (
        "Skincare",
        "Pele Demo",
        "Sérum Facial Vitamina C",
        "Textura leve para usar pela manhã.",
        "79.90",
        None,
        True,
        [("30 ml", None, "0", 10)],
    ),
    (
        "Skincare",
        "Pele Demo",
        "Gel de Limpeza Facial",
        "Remove impurezas sem ressecar.",
        "38.50",
        None,
        False,
        [("150 ml", None, "0", 11)],
    ),
    (
        "Aparelhos",
        "Técnica Exemplo",
        "Secador Profissional",
        "Três temperaturas e jato de ar frio.",
        "289.00",
        "249.00",
        True,
        [("127V", None, "0", 5), ("220V", None, "0", 1)],
    ),
    (
        "Aparelhos",
        "Técnica Exemplo",
        "Prancha Alisadora",
        "Placas flutuantes e aquecimento rápido.",
        "199.00",
        None,
        False,
        [("Bivolt", None, "0", 6)],
    ),
]


def popular_exemplos(db: Session, responsavel: Usuario | None = None) -> tuple[int, int]:
    """Cria categorias e produtos de exemplo se ainda não houver produtos ativos/inativos."""
    db.execute(text("select pg_advisory_xact_lock(hashtextextended('seed_exemplo', 0))"))
    if db.scalar(select(Produto.id).where(Produto.arquivado_em.is_(None)).limit(1)):
        return (0, 0)

    categorias: dict[str, Categoria] = {}
    categorias_criadas = 0
    for i, (nome, descricao) in enumerate(CATEGORIAS):
        slug = gerar_slug(nome)
        existente = db.scalar(
            select(Categoria).where((Categoria.nome == nome) | (Categoria.slug == slug)).limit(1)
        )
        if existente is None:
            existente = Categoria(
                nome=nome, slug=slug_unico(db, Categoria, nome), descricao=descricao, ordem=i
            )
            db.add(existente)
            db.flush()
            categorias_criadas += 1
        categorias[nome] = existente

    observacao = "Estoque inicial (exemplo)" if responsavel else "Estoque inicial"
    for categoria, marca, nome, descricao, preco, promocao, destaque, variacoes in PRODUTOS:
        produto = Produto(
            categoria=categorias[categoria],
            nome=nome,
            slug=slug_unico(db, Produto, nome),
            marca=marca,
            descricao=descricao,
            preco=Decimal(preco),
            preco_promocional=Decimal(promocao) if promocao else None,
            preco_compra=(Decimal(preco) / 2).quantize(Decimal("0.01")),
            destaque=destaque,
            busca=normalizar(f"{nome} {marca} {descricao}"),
        )
        db.add(produto)
        for rotulo, cor, adicional, saldo in variacoes:
            variacao = Variacao(
                produto=produto, nome=rotulo, cor_hex=cor, preco_adicional=Decimal(adicional)
            )
            db.add(variacao)
            db.flush()
            if saldo:
                estoque.movimentar(
                    db, variacao.id, TipoMovimentacao.ENTRADA, saldo, responsavel, observacao
                )
    db.commit()
    return (categorias_criadas, len(PRODUTOS))


def main() -> None:
    if obter_config().ambiente == "producao":
        sys.exit("O seed é só para desenvolvimento.")
    with SessaoLocal() as db:
        categorias_criadas, produtos_criados = popular_exemplos(db)
        if produtos_criados == 0:
            sys.exit("O banco já tem produtos. Nada foi alterado.")
    print(f"{categorias_criadas} categorias e {produtos_criados} produtos criados.")


if __name__ == "__main__":
    main()
