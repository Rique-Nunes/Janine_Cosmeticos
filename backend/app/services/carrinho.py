from datetime import timedelta
from decimal import Decimal

from fastapi import HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Carrinho, CarrinhoItem, Produto, Usuario, Variacao
from app.schemas import CarrinhoItemOut, CarrinhoOut
from app.security import (
    COOKIE_CARRINHO,
    agora,
    apagar_cookie,
    definir_cookie,
    gerar_token,
    hash_token,
    ip_do_cliente,
    limitar,
)
from app.services.precos import preco_da_variacao

DURACAO = timedelta(days=60)
MAXIMO_POR_ITEM = 99


def _filtro_do_dono(request: Request, usuario: Usuario | None):
    if usuario:
        return Carrinho.usuario_id == usuario.id
    token = request.cookies.get(COOKIE_CARRINHO)
    return Carrinho.token_hash == hash_token(token) if token else None


def buscar(
    db: Session, request: Request, usuario: Usuario | None, travar: bool = False
) -> Carrinho | None:
    filtro = _filtro_do_dono(request, usuario)
    if filtro is None:
        return None
    consulta = select(Carrinho).where(filtro)
    return db.scalar(consulta.with_for_update() if travar else consulta)


def _do_usuario(db: Session, usuario_id: int) -> Carrinho:
    db.execute(insert(Carrinho).values(usuario_id=usuario_id).on_conflict_do_nothing())
    return db.scalars(
        select(Carrinho).where(Carrinho.usuario_id == usuario_id).with_for_update()
    ).one()


def _obter_ou_criar(
    db: Session, request: Request, resposta: Response, usuario: Usuario | None
) -> Carrinho:
    if usuario:
        return _do_usuario(db, usuario.id)
    carrinho = buscar(db, request, None, travar=True)
    if carrinho is None:
        # Sem isto, um robô encheria o banco de carrinhos vazios.
        limitar(db, "carrinho-ip", ip_do_cliente(request), 60, timedelta(hours=1))
        token = gerar_token()
        carrinho = Carrinho(token_hash=hash_token(token))
        db.add(carrinho)
        db.flush()
        definir_cookie(resposta, COOKIE_CARRINHO, token, DURACAO)
    return carrinho


def _variacao_a_venda(db: Session, variacao_id: int) -> Variacao:
    variacao = db.scalar(
        select(Variacao)
        .options(joinedload(Variacao.produto).joinedload(Produto.categoria))
        .where(Variacao.id == variacao_id)
    )
    if variacao is None or not disponivel(variacao):
        raise HTTPException(404, "Este produto não está mais disponível.")
    return variacao


def disponivel(variacao: Variacao) -> bool:
    produto = variacao.produto
    return (
        variacao.ativa
        and produto.ativo
        and produto.arquivado_em is None
        and produto.categoria.ativa
    )


def _conferir_quantidade(variacao: Variacao, quantidade: int) -> None:
    if variacao.estoque == 0:
        raise HTTPException(409, "Este produto está esgotado.")
    if quantidade > variacao.estoque:
        raise HTTPException(409, f"Temos só {variacao.estoque} em estoque.")
    if quantidade > MAXIMO_POR_ITEM:
        raise HTTPException(409, f"O limite é de {MAXIMO_POR_ITEM} unidades por produto.")


def adicionar(
    db: Session,
    request: Request,
    resposta: Response,
    usuario: Usuario | None,
    variacao_id: int,
    quantidade: int,
) -> Carrinho:
    variacao = _variacao_a_venda(db, variacao_id)
    carrinho = _obter_ou_criar(db, request, resposta, usuario)
    item = next((i for i in carrinho.itens if i.variacao_id == variacao_id), None)
    total = quantidade + (item.quantidade if item else 0)
    _conferir_quantidade(variacao, total)
    if item:
        item.quantidade = total
    else:
        carrinho.itens.append(CarrinhoItem(variacao_id=variacao_id, quantidade=quantidade))
    carrinho.atualizado_em = agora()
    db.commit()
    return carrinho


def _item(carrinho: Carrinho | None, item_id: int) -> CarrinhoItem:
    item = next((i for i in carrinho.itens if i.id == item_id), None) if carrinho else None
    if item is None:
        raise HTTPException(404, "Item não encontrado no carrinho.")
    return item


def alterar(
    db: Session, request: Request, usuario: Usuario | None, item_id: int, quantidade: int
) -> Carrinho:
    carrinho = buscar(db, request, usuario, travar=True)
    item = _item(carrinho, item_id)
    _conferir_quantidade(_variacao_a_venda(db, item.variacao_id), quantidade)
    item.quantidade = quantidade
    carrinho.atualizado_em = agora()
    db.commit()
    return carrinho


def remover(db: Session, request: Request, usuario: Usuario | None, item_id: int) -> Carrinho:
    carrinho = buscar(db, request, usuario, travar=True)
    item = _item(carrinho, item_id)
    carrinho.itens.remove(item)
    carrinho.atualizado_em = agora()
    db.commit()
    return carrinho


def unir_ao_entrar(db: Session, request: Request, resposta: Response, usuario: Usuario) -> None:
    """Passa os itens do carrinho de visitante para a conta, sem exceder o estoque."""
    if COOKIE_CARRINHO not in request.cookies:
        return
    visitante = buscar(db, request, None, travar=True)
    if visitante:
        destino = _do_usuario(db, usuario.id)
        existentes = {i.variacao_id: i for i in destino.itens}
        for item in visitante.itens:
            estoque = db.scalar(select(Variacao.estoque).where(Variacao.id == item.variacao_id))
            if estoque is None:
                continue
            atual = existentes.get(item.variacao_id)
            soma = item.quantidade + (atual.quantidade if atual else 0)
            if estoque == 0:
                quantidade = min(atual.quantidade if atual else item.quantidade, MAXIMO_POR_ITEM)
            else:
                quantidade = min(soma, estoque, MAXIMO_POR_ITEM)
            if atual:
                atual.quantidade = quantidade
            else:
                destino.itens.append(
                    CarrinhoItem(variacao_id=item.variacao_id, quantidade=quantidade)
                )
        destino.atualizado_em = agora()
        db.delete(visitante)
    apagar_cookie(resposta, COOKIE_CARRINHO)


def montar(db: Session, carrinho: Carrinho | None) -> CarrinhoOut:
    itens: list[CarrinhoItemOut] = []
    if carrinho:
        linhas = db.scalars(
            select(CarrinhoItem)
            .where(CarrinhoItem.carrinho_id == carrinho.id)
            .order_by(CarrinhoItem.id)
            .options(
                joinedload(CarrinhoItem.variacao)
                .joinedload(Variacao.produto)
                .options(joinedload(Produto.categoria), selectinload(Produto.imagens))
            )
        )
        for linha in linhas:
            variacao, produto = linha.variacao, linha.variacao.produto
            preco = preco_da_variacao(produto, variacao)
            if not disponivel(variacao) or variacao.estoque == 0:
                problema = "indisponivel"
            elif linha.quantidade > variacao.estoque:
                problema = "estoque_insuficiente"
            else:
                problema = None
            itens.append(
                CarrinhoItemOut(
                    id=linha.id,
                    variacao_id=variacao.id,
                    produto=produto.nome,
                    slug=produto.slug,
                    variacao=variacao.nome,
                    marca=produto.marca,
                    categoria=produto.categoria.nome,
                    imagem=produto.imagens[0].url if produto.imagens else None,
                    preco=preco,
                    quantidade=linha.quantidade,
                    subtotal=preco * linha.quantidade,
                    estoque=variacao.estoque,
                    problema=problema,
                )
            )
    # Itens indisponíveis aparecem na lista, mas não entram no total.
    validos = [i for i in itens if i.problema != "indisponivel"]
    return CarrinhoOut(
        itens=itens,
        quantidade=sum(i.quantidade for i in validos),
        subtotal=sum((i.subtotal for i in validos), Decimal(0)),
    )
