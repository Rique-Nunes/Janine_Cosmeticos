from math import ceil
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, contains_eager, joinedload, selectinload

from app.db import Db
from app.models import (
    Categoria,
    MovimentacaoEstoque,
    Papel,
    Produto,
    ProdutoImagem,
    TipoMovimentacao,
    Usuario,
    Variacao,
)
from app.routers.catalogo import VISIVEL
from app.schemas import (
    CategoriaAdminOut,
    CategoriaIn,
    DashboardOut,
    EstoqueLinha,
    ImagemOut,
    Mensagem,
    MovimentacaoIn,
    MovimentacaoOut,
    OrdemImagensIn,
    PaginaMovimentacoes,
    PaginaProdutosAdmin,
    ProdutoAdminLinha,
    ProdutoAdminOut,
    ProdutoIn,
)
from app.security import Admin, agora, exigir_admin
from app.seed import popular_exemplos
from app.services import estoque, imagens
from app.services.texto import normalizar, slug_unico

# A dependência no router protege todas as rotas, inclusive as que forem criadas depois.
router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(exigir_admin)])

MAXIMO_IMAGENS = 8
Pagina = Annotated[int, Query(ge=1, le=10000)]


# Categorias


@router.get("/categorias")
def listar_categorias(db: Db) -> list[CategoriaAdminOut]:
    total = (
        select(func.count(Produto.id))
        .where(Produto.categoria_id == Categoria.id, Produto.arquivado_em.is_(None))
        .correlate(Categoria)
        .scalar_subquery()
    )
    linhas = db.execute(select(Categoria, total).order_by(Categoria.ordem, Categoria.nome))
    return [
        CategoriaAdminOut.model_validate(c).model_copy(update={"total_produtos": n})
        for c, n in linhas
    ]


def _categoria_out(db: Session, categoria: Categoria) -> CategoriaAdminOut:
    total = db.scalar(
        select(func.count(Produto.id)).where(
            Produto.categoria_id == categoria.id, Produto.arquivado_em.is_(None)
        )
    )
    return CategoriaAdminOut.model_validate(categoria).model_copy(
        update={"total_produtos": total or 0}
    )


def _salvar_categoria(db: Session, categoria: Categoria) -> CategoriaAdminOut:
    try:
        db.commit()
    except IntegrityError as erro:
        db.rollback()
        raise HTTPException(409, "Já existe uma categoria com este nome.") from erro
    return _categoria_out(db, categoria)


@router.post("/categorias", status_code=201, response_model=CategoriaAdminOut)
def criar_categoria(dados: CategoriaIn, db: Db) -> CategoriaAdminOut:
    categoria = Categoria(**dados.model_dump(), slug=slug_unico(db, Categoria, dados.nome))
    db.add(categoria)
    return _salvar_categoria(db, categoria)


@router.put("/categorias/{categoria_id}", response_model=CategoriaAdminOut)
def editar_categoria(categoria_id: int, dados: CategoriaIn, db: Db) -> CategoriaAdminOut:
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        raise HTTPException(404, "Categoria não encontrada.")
    # O slug não muda, para não quebrar links já compartilhados.
    for campo, valor in dados.model_dump().items():
        setattr(categoria, campo, valor)
    return _salvar_categoria(db, categoria)


@router.delete("/categorias/{categoria_id}", status_code=204)
def excluir_categoria(categoria_id: int, db: Db) -> None:
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        raise HTTPException(404, "Categoria não encontrada.")
    db.delete(categoria)
    try:
        db.commit()
    except IntegrityError as erro:
        db.rollback()
        raise HTTPException(
            409, "Esta categoria tem produtos. Mova-os antes ou apenas desative a categoria."
        ) from erro


# Produtos


@router.get("/produtos")
def listar_produtos(
    db: Db,
    busca: Annotated[str, Query(max_length=100)] = "",
    categoria_id: int | None = None,
    situacao: Literal["todos", "ativos", "inativos"] = "todos",
    pagina: Pagina = 1,
) -> PaginaProdutosAdmin:
    por_pagina = 15
    filtros = [Produto.arquivado_em.is_(None)]
    filtros += [Produto.busca.contains(t, autoescape=True) for t in normalizar(busca).split()]
    if categoria_id:
        filtros.append(Produto.categoria_id == categoria_id)
    if situacao != "todos":
        filtros.append(Produto.ativo.is_(situacao == "ativos"))
    total = db.scalar(select(func.count()).select_from(Produto).where(*filtros))
    paginas = max(1, ceil(total / por_pagina))
    pagina = min(pagina, paginas)
    produtos = db.scalars(
        select(Produto)
        .where(*filtros)
        .options(
            joinedload(Produto.categoria),
            selectinload(Produto.imagens),
            selectinload(Produto.variacoes),
        )
        .order_by(Produto.id.desc())
        .limit(por_pagina)
        .offset((pagina - 1) * por_pagina)
    )
    itens = [
        ProdutoAdminLinha(
            id=p.id,
            nome=p.nome,
            slug=p.slug,
            marca=p.marca,
            categoria=p.categoria.nome,
            imagem=p.imagens[0].url if p.imagens else None,
            preco=p.preco,
            preco_promocional=p.preco_promocional,
            preco_compra=p.preco_compra,
            ativo=p.ativo,
            destaque=p.destaque,
            estoque=sum(v.estoque for v in p.variacoes if v.ativa),
        )
        for p in produtos
    ]
    return PaginaProdutosAdmin(itens=itens, total=total, pagina=pagina, paginas=paginas)


def _produto(db: Session, produto_id: int, travar: bool = False) -> Produto:
    consulta = select(Produto).where(Produto.id == produto_id)
    produto = db.scalar(consulta.with_for_update() if travar else consulta)
    if produto is None or produto.arquivado_em is not None:
        raise HTTPException(404, "Produto não encontrado.")
    return produto


def _aplicar(db: Session, produto: Produto, dados: ProdutoIn, admin: Usuario) -> None:
    if db.get(Categoria, dados.categoria_id) is None:
        raise HTTPException(422, "Categoria não encontrada.")
    for campo, valor in dados.model_dump(exclude={"variacoes"}).items():
        setattr(produto, campo, valor)
    produto.busca = normalizar(f"{dados.nome} {dados.marca} {dados.descricao}")

    atuais = {v.id: v for v in produto.variacoes}
    novas: list[tuple[Variacao, int]] = []
    atualizar_existentes: list[tuple[Variacao, dict]] = []
    for item in dados.variacoes:
        campos = item.model_dump(exclude={"id", "estoque_inicial"})
        if item.id is None:
            variacao = Variacao(**campos)
            produto.variacoes.append(variacao)
            novas.append((variacao, item.estoque_inicial))
        elif item.id in atuais:
            atualizar_existentes.append((atuais[item.id], campos))
        else:
            raise HTTPException(422, "Variação não pertence a este produto.")
    try:
        # Evita violar UNIQUE quando duas variações trocam nome ou SKU no mesmo salvamento.
        nomes_antigos = {v.nome for v, _ in atualizar_existentes}
        skus_antigos = {v.sku for v, _ in atualizar_existentes if v.sku is not None}
        troca_nome = any(
            c["nome"] != v.nome and c["nome"] in nomes_antigos for v, c in atualizar_existentes
        )
        troca_sku = any(
            c["sku"] is not None and c["sku"] != v.sku and c["sku"] in skus_antigos
            for v, c in atualizar_existentes
        )
        if troca_nome or troca_sku:
            for variacao, campos in atualizar_existentes:
                if troca_nome and campos["nome"] != variacao.nome:
                    variacao.nome = f"~{variacao.id}~{uuid4().hex[:12]}"
                if troca_sku and campos["sku"] != variacao.sku:
                    variacao.sku = f"~{variacao.id}~{uuid4().hex[:12]}"
            db.flush()
        for variacao, campos in atualizar_existentes:
            for campo, valor in campos.items():
                setattr(variacao, campo, valor)

        db.flush()
        for variacao, quantidade in novas:
            if quantidade:
                estoque.movimentar(
                    db, variacao.id, TipoMovimentacao.ENTRADA, quantidade, admin, "Estoque inicial"
                )
        db.commit()
    except IntegrityError as erro:
        db.rollback()
        diag = getattr(getattr(erro, "orig", None), "diag", None)
        if getattr(diag, "constraint_name", None) == "uq_produtos_slug":
            raise HTTPException(
                409, "Já existe um produto com este endereço. Tente salvar novamente."
            ) from erro
        raise HTTPException(409, "Já existe uma variação com este nome ou SKU.") from erro


@router.post("/produtos", status_code=201, response_model=ProdutoAdminOut)
def criar_produto(dados: ProdutoIn, admin: Admin, db: Db) -> Produto:
    if any(v.id is not None for v in dados.variacoes):
        raise HTTPException(422, "Um produto novo só pode ter variações novas.")
    produto = Produto(slug=slug_unico(db, Produto, dados.nome), categoria_id=dados.categoria_id)
    db.add(produto)
    with db.no_autoflush:
        _aplicar(db, produto, dados, admin)
    return produto


@router.post("/produtos/exemplos", status_code=201)
def gerar_produtos_exemplo(admin: Admin, db: Db) -> Mensagem:
    """Popula um catálogo de demonstração quando não há produtos cadastrados."""
    categorias_criadas, produtos_criados = popular_exemplos(db, admin)
    if produtos_criados == 0:
        raise HTTPException(
            409, "Já existem produtos cadastrados. Exclua-os antes de gerar exemplos."
        )
    detalhe_cat = f" e {categorias_criadas} categoria(s)" if categorias_criadas else ""
    return Mensagem(mensagem=f"{produtos_criados} produtos de exemplo{detalhe_cat} criados.")


@router.get("/produtos/{produto_id}", response_model=ProdutoAdminOut)
def ver_produto(produto_id: int, db: Db) -> Produto:
    return _produto(db, produto_id)


@router.put("/produtos/{produto_id}", response_model=ProdutoAdminOut)
def editar_produto(produto_id: int, dados: ProdutoIn, admin: Admin, db: Db) -> Produto:
    produto = _produto(db, produto_id)
    with db.no_autoflush:
        _aplicar(db, produto, dados, admin)
    return produto


@router.delete("/produtos/{produto_id}", status_code=204)
def arquivar_produto(produto_id: int, db: Db) -> None:
    """Tira o produto da loja e do painel, preservando o histórico de estoque."""
    _produto(db, produto_id).arquivado_em = agora()
    db.commit()


# Imagens


@router.post("/produtos/{produto_id}/imagens", status_code=201, response_model=ImagemOut)
def enviar_imagem(produto_id: int, arquivo: UploadFile, db: Db) -> ProdutoImagem:
    produto = _produto(db, produto_id, travar=True)
    if len(produto.imagens) >= MAXIMO_IMAGENS:
        raise HTTPException(409, f"O limite é de {MAXIMO_IMAGENS} fotos por produto.")
    nome = imagens.salvar(arquivo.file.read(imagens.TAMANHO_MAXIMO + 1))
    ordem = max((i.ordem for i in produto.imagens), default=-1) + 1
    imagem = ProdutoImagem(arquivo=nome, ordem=ordem)
    produto.imagens.append(imagem)
    try:
        db.commit()
    except Exception:
        db.rollback()
        imagens.apagar(nome)
        raise
    return imagem


@router.put("/produtos/{produto_id}/imagens/ordem", status_code=204)
def ordenar_imagens(produto_id: int, dados: OrdemImagensIn, db: Db) -> None:
    por_id = {i.id: i for i in _produto(db, produto_id).imagens}
    if sorted(dados.ids) != sorted(por_id):
        raise HTTPException(422, "A lista de fotos está desatualizada. Recarregue a página.")
    for ordem, imagem_id in enumerate(dados.ids):
        por_id[imagem_id].ordem = ordem
    db.commit()


@router.delete("/produtos/{produto_id}/imagens/{imagem_id}", status_code=204)
def excluir_imagem(produto_id: int, imagem_id: int, db: Db) -> None:
    produto = _produto(db, produto_id)
    imagem = next((i for i in produto.imagens if i.id == imagem_id), None)
    if imagem is None:
        raise HTTPException(404, "Foto não encontrada.")
    produto.imagens.remove(imagem)
    db.commit()
    imagens.apagar(imagem.arquivo)


# Estoque


def _consulta_estoque():
    return (
        select(Variacao)
        .join(Variacao.produto)
        .where(Variacao.ativa, Produto.arquivado_em.is_(None))
        .options(
            contains_eager(Variacao.produto).options(
                selectinload(Produto.imagens), selectinload(Produto.categoria)
            )
        )
    )


def _linha_estoque(variacao: Variacao) -> EstoqueLinha:
    produto = variacao.produto
    return EstoqueLinha(
        variacao_id=variacao.id,
        produto_id=produto.id,
        produto=produto.nome,
        variacao=variacao.nome,
        sku=variacao.sku,
        categoria=produto.categoria.nome,
        imagem=produto.imagens[0].url if produto.imagens else None,
        estoque=variacao.estoque,
        estoque_minimo=variacao.estoque_minimo,
    )


@router.get("/estoque")
def listar_estoque(
    db: Db,
    busca: Annotated[str, Query(max_length=100)] = "",
    situacao: Literal["todos", "baixo", "esgotado"] = "todos",
) -> list[EstoqueLinha]:
    consulta = _consulta_estoque()
    for termo in normalizar(busca).split():
        consulta = consulta.where(
            or_(
                Produto.busca.contains(termo, autoescape=True),
                Variacao.nome.icontains(termo, autoescape=True),
                Variacao.sku.icontains(termo, autoescape=True),
            )
        )
    if situacao == "baixo":
        consulta = consulta.where(Variacao.estoque <= Variacao.estoque_minimo, Variacao.estoque > 0)
    elif situacao == "esgotado":
        consulta = consulta.where(Variacao.estoque == 0)
    return [_linha_estoque(v) for v in db.scalars(consulta.order_by(Produto.nome, Variacao.id))]


def _movimentacao_out(m: MovimentacaoEstoque) -> MovimentacaoOut:
    return MovimentacaoOut(
        id=m.id,
        criado_em=m.criado_em,
        produto=m.variacao.produto.nome,
        variacao=m.variacao.nome,
        tipo=m.tipo,
        quantidade=m.quantidade,
        saldo=m.saldo,
        responsavel=m.usuario.nome if m.usuario else None,
        observacao=m.observacao,
    )


def _movimentacoes(db: Session, limite: int, inicio: int = 0) -> list[MovimentacaoOut]:
    linhas = db.scalars(
        select(MovimentacaoEstoque)
        .options(
            joinedload(MovimentacaoEstoque.variacao).joinedload(Variacao.produto),
            joinedload(MovimentacaoEstoque.usuario),
        )
        .order_by(MovimentacaoEstoque.id.desc())
        .limit(limite)
        .offset(inicio)
    )
    return [_movimentacao_out(m) for m in linhas]


@router.get("/estoque/movimentacoes")
def listar_movimentacoes(db: Db, pagina: Pagina = 1) -> PaginaMovimentacoes:
    por_pagina = 20
    total = db.scalar(select(func.count()).select_from(MovimentacaoEstoque))
    paginas = max(1, ceil(total / por_pagina))
    pagina = min(pagina, paginas)
    return PaginaMovimentacoes(
        itens=_movimentacoes(db, por_pagina, (pagina - 1) * por_pagina),
        total=total,
        pagina=pagina,
        paginas=paginas,
    )


@router.post("/estoque/movimentacoes", status_code=201)
def registrar_movimentacao(dados: MovimentacaoIn, admin: Admin, db: Db) -> MovimentacaoOut:
    movimentacao = estoque.movimentar(
        db, dados.variacao_id, dados.tipo, dados.quantidade, admin, dados.observacao
    )
    db.commit()
    return _movimentacao_out(movimentacao)


# Painel


@router.get("/dashboard")
def dashboard(db: Db) -> DashboardOut:
    visiveis = (
        select(Variacao)
        .join(Variacao.produto)
        .join(Produto.categoria)
        .where(
            Variacao.ativa,
            Produto.ativo,
            Produto.arquivado_em.is_(None),
            Categoria.ativa,
        )
    )
    baixo = (Variacao.estoque > 0) & (Variacao.estoque <= Variacao.estoque_minimo)
    unidades, estoque_baixo, esgotados = db.execute(
        visiveis.with_only_columns(
            func.coalesce(func.sum(Variacao.estoque), 0),
            func.count().filter(baixo),
            func.count().filter(Variacao.estoque == 0),
        )
    ).one()
    alertas = db.scalars(
        _consulta_estoque()
        .join(Produto.categoria)
        .where(
            Produto.ativo,
            Categoria.ativa,
            Variacao.estoque <= Variacao.estoque_minimo,
        )
        .order_by(Variacao.estoque, Produto.nome)
        .limit(6)
    )
    return DashboardOut(
        produtos_ativos=db.scalar(
            select(func.count()).select_from(Produto).join(Produto.categoria).where(*VISIVEL)
        ),
        unidades=unidades,
        estoque_baixo=estoque_baixo,
        esgotados=esgotados,
        clientes=db.scalar(
            select(func.count()).select_from(Usuario).where(Usuario.papel == Papel.CLIENTE)
        ),
        alertas=[_linha_estoque(v) for v in alertas],
        movimentacoes=_movimentacoes(db, 6),
    )
