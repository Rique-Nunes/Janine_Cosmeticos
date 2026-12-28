from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

Dinheiro = Numeric(10, 2)


def _enum(tipo: type[StrEnum], nome: str) -> Enum:
    return Enum(tipo, name=nome, values_callable=lambda e: [i.value for i in e])


class Papel(StrEnum):
    CLIENTE = "cliente"
    ADMIN = "admin"


class TipoToken(StrEnum):
    REDEFINIR_SENHA = "redefinir_senha"
    VERIFICAR_EMAIL = "verificar_email"


class TipoMovimentacao(StrEnum):
    ENTRADA = "entrada"
    SAIDA = "saida"
    AJUSTE = "ajuste"


class ComData:
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Usuario(ComData, Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    senha_hash: Mapped[str | None] = mapped_column(String(255))
    google_sub: Mapped[str | None] = mapped_column(String(255), unique=True)
    papel: Mapped[Papel] = mapped_column(_enum(Papel, "papel"), default=Papel.CLIENTE)
    ativo: Mapped[bool] = mapped_column(default=True)
    telefone: Mapped[str | None] = mapped_column(String(11))
    cpf: Mapped[str | None] = mapped_column(String(11))
    email_verificado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Verificação em duas etapas. Só exige código quando `totp_ativado_em` está preenchido.
    totp_segredo: Mapped[str | None] = mapped_column(String(32))
    totp_ultimo: Mapped[int | None] = mapped_column(BigInteger)
    totp_ativado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    enderecos: Mapped[list[Endereco]] = relationship(
        cascade="all, delete-orphan", order_by="Endereco.id"
    )


class Endereco(ComData, Base):
    __tablename__ = "enderecos"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True
    )
    apelido: Mapped[str] = mapped_column(String(40))
    cep: Mapped[str] = mapped_column(String(8))
    uf: Mapped[str] = mapped_column(String(2))
    cidade: Mapped[str] = mapped_column(String(100))
    bairro: Mapped[str] = mapped_column(String(100))
    rua: Mapped[str] = mapped_column(String(150))
    numero: Mapped[str] = mapped_column(String(20))
    complemento: Mapped[str | None] = mapped_column(String(100))


class Sessao(ComData, Base):
    __tablename__ = "sessoes"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True
    )
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    usuario: Mapped[Usuario] = relationship()


class TokenEmail(ComData, Base):
    __tablename__ = "tokens_email"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True
    )
    tipo: Mapped[TipoToken] = mapped_column(_enum(TipoToken, "tipo_token"))
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    usuario: Mapped[Usuario] = relationship()


class CodigoRecuperacao(Base):
    """Entrada de uso único para quem perdeu o aplicativo autenticador."""

    __tablename__ = "codigos_recuperacao"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True
    )
    codigo_hash: Mapped[str] = mapped_column(String(64))


class Aparelho(Base):
    """Aparelho que já entrou na conta: tentativas de terceiros não o deixam de fora."""

    __tablename__ = "aparelhos"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True
    )
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Tentativa(ComData, Base):
    """Registro usado para limitar tentativas de login e envio de e-mails."""

    __tablename__ = "tentativas"
    __table_args__ = (Index("ix_tentativas_chave_criado_em", "chave", "criado_em"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    chave: Mapped[str] = mapped_column(String(64))


class Categoria(ComData, Base):
    __tablename__ = "categorias"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), unique=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    descricao: Mapped[str] = mapped_column(String(200), default="")
    ordem: Mapped[int] = mapped_column(default=0)
    ativa: Mapped[bool] = mapped_column(default=True)


class Produto(ComData, Base):
    __tablename__ = "produtos"
    __table_args__ = (
        CheckConstraint("preco > 0", name="preco_positivo"),
        CheckConstraint("preco_compra >= 0", name="preco_compra_valido"),
        CheckConstraint(
            "preco_promocional IS NULL OR (preco_promocional > 0 AND preco_promocional < preco)",
            name="promocao_menor_que_preco",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # RESTRICT: excluir uma categoria nunca apaga produtos.
    categoria_id: Mapped[int] = mapped_column(
        ForeignKey("categorias.id", ondelete="RESTRICT"), index=True
    )
    nome: Mapped[str] = mapped_column(String(150))
    slug: Mapped[str] = mapped_column(String(180), unique=True)
    marca: Mapped[str] = mapped_column(String(100), index=True)
    descricao: Mapped[str] = mapped_column(Text, default="")
    preco: Mapped[Decimal] = mapped_column(Dinheiro)
    preco_promocional: Mapped[Decimal | None] = mapped_column(Dinheiro)
    preco_compra: Mapped[Decimal] = mapped_column(Dinheiro, default=Decimal(0))
    destaque: Mapped[bool] = mapped_column(default=False)
    ativo: Mapped[bool] = mapped_column(default=True)
    arquivado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Nome, marca e descrição sem acento e em minúsculas, para a busca.
    busca: Mapped[str] = mapped_column(Text, default="")

    categoria: Mapped[Categoria] = relationship()
    imagens: Mapped[list[ProdutoImagem]] = relationship(
        cascade="all, delete-orphan", order_by="ProdutoImagem.ordem, ProdutoImagem.id"
    )
    variacoes: Mapped[list[Variacao]] = relationship(
        back_populates="produto", cascade="all, delete-orphan", order_by="Variacao.id"
    )


class ProdutoImagem(ComData, Base):
    __tablename__ = "produto_imagens"

    id: Mapped[int] = mapped_column(primary_key=True)
    produto_id: Mapped[int] = mapped_column(
        ForeignKey("produtos.id", ondelete="CASCADE"), index=True
    )
    arquivo: Mapped[str] = mapped_column(String(80))
    ordem: Mapped[int] = mapped_column(default=0)

    @property
    def url(self) -> str:
        return f"/media/{self.arquivo}"


class Variacao(ComData, Base):
    __tablename__ = "variacoes"
    __table_args__ = (
        CheckConstraint("estoque >= 0", name="estoque_nao_negativo"),
        CheckConstraint("preco_adicional >= 0", name="preco_adicional_valido"),
        UniqueConstraint("produto_id", "nome", name="uq_variacoes_produto_nome"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    produto_id: Mapped[int] = mapped_column(
        ForeignKey("produtos.id", ondelete="CASCADE"), index=True
    )
    nome: Mapped[str] = mapped_column(String(80))
    cor_hex: Mapped[str | None] = mapped_column(String(7))
    sku: Mapped[str | None] = mapped_column(String(60), unique=True)
    preco_adicional: Mapped[Decimal] = mapped_column(Dinheiro, default=Decimal(0))
    # Só app.services.estoque altera este campo, sempre junto de uma movimentação.
    estoque: Mapped[int] = mapped_column(default=0)
    estoque_minimo: Mapped[int] = mapped_column(default=3)
    ativa: Mapped[bool] = mapped_column(default=True)

    produto: Mapped[Produto] = relationship(back_populates="variacoes")


class MovimentacaoEstoque(ComData, Base):
    __tablename__ = "movimentacoes_estoque"

    id: Mapped[int] = mapped_column(primary_key=True)
    variacao_id: Mapped[int] = mapped_column(
        ForeignKey("variacoes.id", ondelete="CASCADE"), index=True
    )
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id", ondelete="SET NULL"))
    tipo: Mapped[TipoMovimentacao] = mapped_column(_enum(TipoMovimentacao, "tipo_movimentacao"))
    quantidade: Mapped[int]  # diferença com sinal
    saldo: Mapped[int]
    observacao: Mapped[str] = mapped_column(String(200), default="")

    variacao: Mapped[Variacao] = relationship()
    usuario: Mapped[Usuario | None] = relationship()


class Carrinho(ComData, Base):
    __tablename__ = "carrinhos"
    __table_args__ = (
        CheckConstraint("(usuario_id IS NULL) <> (token_hash IS NULL)", name="um_dono"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), unique=True
    )
    token_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    itens: Mapped[list[CarrinhoItem]] = relationship(
        cascade="all, delete-orphan", order_by="CarrinhoItem.id"
    )


class CarrinhoItem(ComData, Base):
    __tablename__ = "carrinho_itens"
    __table_args__ = (
        CheckConstraint("quantidade > 0", name="quantidade_positiva"),
        UniqueConstraint("carrinho_id", "variacao_id", name="uq_carrinho_itens_variacao"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    carrinho_id: Mapped[int] = mapped_column(ForeignKey("carrinhos.id", ondelete="CASCADE"))
    variacao_id: Mapped[int] = mapped_column(ForeignKey("variacoes.id", ondelete="CASCADE"))
    quantidade: Mapped[int]

    variacao: Mapped[Variacao] = relationship()


class ConfiguracaoLoja(Base):
    """Contatos e textos editados pelo painel. Uma única linha; campo vazio não aparece no site."""

    __tablename__ = "configuracao_loja"
    __table_args__ = (CheckConstraint("id = 1", name="linha_unica"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False, default=1)
    razao_social: Mapped[str] = mapped_column(String(150), default="")
    cnpj: Mapped[str] = mapped_column(String(14), default="")
    whatsapp: Mapped[str] = mapped_column(String(11), default="")
    email: Mapped[str] = mapped_column(String(254), default="")
    instagram: Mapped[str] = mapped_column(String(30), default="")
    facebook: Mapped[str] = mapped_column(String(50), default="")
    endereco: Mapped[str] = mapped_column(String(250), default="")
    horario: Mapped[str] = mapped_column(String(150), default="")
    privacidade: Mapped[str] = mapped_column(Text, default="")
    trocas: Mapped[str] = mapped_column(Text, default="")
    entrega: Mapped[str] = mapped_column(Text, default="")
