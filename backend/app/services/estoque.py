from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MovimentacaoEstoque, TipoMovimentacao, Usuario, Variacao


def movimentar(
    db: Session,
    variacao_id: int,
    tipo: TipoMovimentacao,
    quantidade: int,
    usuario: Usuario | None,
    observacao: str = "",
) -> MovimentacaoEstoque:
    """Único ponto que altera o saldo. Trava a variação até o fim da transação."""
    variacao = db.scalar(
        select(Variacao)
        .where(Variacao.id == variacao_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if variacao is None:
        raise HTTPException(404, "Variação não encontrada.")

    diferenca = {
        TipoMovimentacao.ENTRADA: quantidade,
        TipoMovimentacao.SAIDA: -quantidade,
        TipoMovimentacao.AJUSTE: quantidade - variacao.estoque,
    }[tipo]
    if variacao.estoque + diferenca < 0:
        raise HTTPException(409, f"Saldo insuficiente: há {variacao.estoque} em estoque.")

    variacao.estoque += diferenca
    movimentacao = MovimentacaoEstoque(
        variacao_id=variacao.id,
        usuario_id=usuario.id if usuario else None,
        tipo=tipo,
        quantidade=diferenca,
        saldo=variacao.estoque,
        observacao=observacao,
    )
    db.add(movimentacao)
    db.flush()
    return movimentacao
