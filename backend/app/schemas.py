import re
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
    validate_email,
)

from app.models import Papel, TipoMovimentacao
from app.services.senhas import senha_comum
from app.services.texto import cnpj_valido, cpf_valido, so_digitos


def _texto(maximo: int, minimo: int = 1):
    return Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=minimo, max_length=maximo)
    ]


def _senha_nova(valor: str) -> str:
    if senha_comum(valor):
        raise ValueError("Esta senha é fácil de adivinhar. Misture palavras e números")
    return valor


def _cpf(valor: str) -> str:
    valor = so_digitos(valor)
    if not cpf_valido(valor):
        raise ValueError("CPF inválido")
    return valor


def _telefone(valor: str) -> str:
    valor = so_digitos(valor)
    if len(valor) not in (10, 11):
        raise ValueError("Telefone deve ter DDD e número")
    return valor


def _email_ou_vazio(valor: str) -> str:
    valor = valor.strip()
    return validate_email(valor)[1].lower() if valor else ""


def _cnpj(valor: str) -> str:
    valor = re.sub(r"[^A-Z0-9]", "", valor.upper())
    if valor and not cnpj_valido(valor):
        raise ValueError("CNPJ inválido")
    return valor


def _perfil_social(maximo: int):
    """Aceita @nome, nome ou o endereço completo do perfil e guarda só o nome."""

    def validar(valor: str) -> str:
        nome = re.sub(r"^(https?://)?(www\.|m\.)?(instagram|facebook)\.com/", "", valor.strip())
        nome = nome.split("?")[0].strip("/").removeprefix("@")
        if nome and not re.fullmatch(rf"[A-Za-z0-9._-]{{1,{maximo}}}", nome):
            raise ValueError("Informe só o nome do perfil, como @janinecosmeticos")
        return nome

    return validar


def _cep(valor: str) -> str:
    valor = so_digitos(valor)
    if len(valor) != 8:
        raise ValueError("CEP deve ter 8 dígitos")
    return valor


def _vazio_vira_nulo(valor: object) -> object:
    return None if isinstance(valor, str) and not valor.strip() else valor


Vazio = BeforeValidator(_vazio_vira_nulo)
Email = Annotated[EmailStr, AfterValidator(str.lower)]
Senha = Annotated[str, Field(min_length=8, max_length=128), AfterValidator(_senha_nova)]
Preco = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
Quantidade = Annotated[int, Field(ge=1, le=99)]


class Saida(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Mensagem(BaseModel):
    mensagem: str


# Autenticação


class CadastroIn(BaseModel):
    nome: _texto(120, 2)
    email: Email
    senha: Senha
    # Campo isca: invisível no site, só robôs preenchem.
    recado: Annotated[str, Field(max_length=500)] = ""


class LoginIn(BaseModel):
    email: Email
    senha: Annotated[str, Field(min_length=1, max_length=128)]
    # Só para contas com verificação em duas etapas.
    codigo: Annotated[str, Field(max_length=30)] = ""


class EmailIn(BaseModel):
    email: Email


class TokenIn(BaseModel):
    token: Annotated[str, Field(min_length=20, max_length=100)]


class RedefinirSenhaIn(TokenIn):
    senha: Senha


class UsuarioOut(Saida):
    id: int
    nome: str
    email: str
    papel: Papel
    telefone: str | None
    cpf: str | None
    email_verificado: bool
    tem_senha: bool


class OpcoesLogin(BaseModel):
    google: bool


# Conta


class PerfilIn(BaseModel):
    nome: _texto(120, 2)
    telefone: Annotated[Annotated[str, AfterValidator(_telefone)] | None, Vazio] = None
    cpf: Annotated[Annotated[str, AfterValidator(_cpf)] | None, Vazio] = None


class TrocarSenhaIn(BaseModel):
    senha_atual: Annotated[str, Field(min_length=1, max_length=128)]
    senha_nova: Senha


class ExcluirContaIn(BaseModel):
    """Senha da conta ou, para quem só entra com Google, o próprio e-mail."""

    confirmacao: Annotated[str, Field(min_length=1, max_length=254)]


class EnderecoIn(BaseModel):
    apelido: _texto(40) = "Casa"
    cep: Annotated[str, AfterValidator(_cep)]
    uf: Annotated[
        str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{2}$")
    ]
    cidade: _texto(100)
    bairro: _texto(100)
    rua: _texto(150)
    numero: _texto(20)
    complemento: Annotated[_texto(100) | None, Vazio] = None


class EnderecoOut(Saida):
    id: int
    apelido: str
    cep: str
    uf: str
    cidade: str
    bairro: str
    rua: str
    numero: str
    complemento: str | None


# Catálogo


class CategoriaOut(Saida):
    id: int
    nome: str
    slug: str
    descricao: str
    total_produtos: int = 0


class ProdutoCard(BaseModel):
    id: int
    nome: str
    slug: str
    marca: str
    categoria: str
    imagem: str | None
    preco: Decimal
    preco_original: Decimal | None
    a_partir_de: bool
    esgotado: bool


class VariacaoOut(BaseModel):
    id: int
    nome: str
    cor_hex: str | None
    preco: Decimal
    preco_original: Decimal | None
    estoque: int


class ProdutoOut(BaseModel):
    id: int
    nome: str
    slug: str
    marca: str
    descricao: str
    categoria: CategoriaOut
    imagens: list[str]
    variacoes: list[VariacaoOut]
    relacionados: list[ProdutoCard]


class PaginaProdutos(BaseModel):
    itens: list[ProdutoCard]
    total: int
    pagina: int
    paginas: int


Ordenacao = Literal["recentes", "menor_preco", "maior_preco", "nome"]


# Carrinho


class CarrinhoAdicionarIn(BaseModel):
    variacao_id: int
    quantidade: Quantidade = 1


class CarrinhoQuantidadeIn(BaseModel):
    quantidade: Quantidade


class CarrinhoItemOut(BaseModel):
    id: int
    variacao_id: int
    produto: str
    slug: str
    variacao: str
    marca: str
    categoria: str
    imagem: str | None
    preco: Decimal
    quantidade: int
    subtotal: Decimal
    estoque: int
    problema: Literal["indisponivel", "estoque_insuficiente"] | None


class CarrinhoOut(BaseModel):
    itens: list[CarrinhoItemOut]
    quantidade: int
    subtotal: Decimal


# Administração


class CategoriaIn(BaseModel):
    nome: _texto(60, 2)
    descricao: _texto(200, 0) = ""
    ordem: Annotated[int, Field(ge=0, le=999)] = 0
    ativa: bool = True


class CategoriaAdminOut(CategoriaOut):
    ordem: int
    ativa: bool


class VariacaoIn(BaseModel):
    id: int | None = None
    nome: _texto(80)
    cor_hex: Annotated[
        Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")] | None, Vazio
    ] = None
    sku: Annotated[_texto(60) | None, Vazio] = None
    preco_adicional: Preco = Decimal(0)
    estoque_minimo: Annotated[int, Field(ge=0, le=9999)] = 3
    ativa: bool = True
    # Usado só ao criar a variação. Depois, o saldo muda por movimentação.
    estoque_inicial: Annotated[int, Field(ge=0, le=99999)] = 0


class ProdutoIn(BaseModel):
    nome: _texto(150, 2)
    marca: _texto(100)
    descricao: _texto(5000, 0) = ""
    categoria_id: int
    preco: Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
    preco_promocional: Annotated[
        Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)] | None, Vazio
    ] = None
    preco_compra: Preco = Decimal(0)
    destaque: bool = False
    ativo: bool = True
    variacoes: Annotated[list[VariacaoIn], Field(min_length=1, max_length=60)]

    @model_validator(mode="after")
    def conferir(self):
        if self.preco_promocional is not None and self.preco_promocional >= self.preco:
            raise ValueError("O preço promocional deve ser menor que o preço normal")
        nomes = [v.nome.lower() for v in self.variacoes]
        if len(set(nomes)) != len(nomes):
            raise ValueError("Há variações com o mesmo nome")
        return self


class ImagemOut(Saida):
    id: int
    url: str


class VariacaoAdminOut(Saida):
    id: int
    nome: str
    cor_hex: str | None
    sku: str | None
    preco_adicional: Decimal
    estoque: int
    estoque_minimo: int
    ativa: bool


class ProdutoAdminOut(Saida):
    id: int
    nome: str
    slug: str
    marca: str
    descricao: str
    categoria_id: int
    preco: Decimal
    preco_promocional: Decimal | None
    preco_compra: Decimal
    destaque: bool
    ativo: bool
    imagens: list[ImagemOut]
    variacoes: list[VariacaoAdminOut]


class ProdutoAdminLinha(BaseModel):
    id: int
    nome: str
    slug: str
    marca: str
    categoria: str
    imagem: str | None
    preco: Decimal
    preco_promocional: Decimal | None
    preco_compra: Decimal
    ativo: bool
    destaque: bool
    estoque: int


class PaginaProdutosAdmin(BaseModel):
    itens: list[ProdutoAdminLinha]
    total: int
    pagina: int
    paginas: int


class OrdemImagensIn(BaseModel):
    ids: list[int]


class MovimentacaoIn(BaseModel):
    variacao_id: int
    tipo: TipoMovimentacao
    # Entrada e saída: unidades movimentadas. Ajuste: novo saldo contado.
    quantidade: Annotated[int, Field(ge=0, le=99999)]
    observacao: _texto(200, 0) = ""

    @model_validator(mode="after")
    def conferir(self):
        if self.tipo is not TipoMovimentacao.AJUSTE and self.quantidade == 0:
            raise ValueError("Informe ao menos 1 unidade")
        return self


class MovimentacaoOut(BaseModel):
    id: int
    criado_em: datetime
    produto: str
    variacao: str
    tipo: TipoMovimentacao
    quantidade: int
    saldo: int
    responsavel: str | None
    observacao: str


class PaginaMovimentacoes(BaseModel):
    itens: list[MovimentacaoOut]
    total: int
    pagina: int
    paginas: int


class EstoqueLinha(BaseModel):
    variacao_id: int
    produto_id: int
    produto: str
    variacao: str
    sku: str | None
    categoria: str
    imagem: str | None
    estoque: int
    estoque_minimo: int


class DashboardOut(BaseModel):
    produtos_ativos: int
    unidades: int
    estoque_baixo: int
    esgotados: int
    clientes: int
    alertas: list[EstoqueLinha]
    movimentacoes: list[MovimentacaoOut]


# Verificação em duas etapas


Codigo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=6, max_length=30)]


class SenhaIn(BaseModel):
    senha: Annotated[str, Field(min_length=1, max_length=128)]


class AtivarDoisFatoresIn(BaseModel):
    codigo: Codigo


class DesativarDoisFatoresIn(SenhaIn):
    codigo: Codigo


class DoisFatoresOut(BaseModel):
    ativo: bool
    codigos_restantes: int


class ConfiguracaoDoisFatores(BaseModel):
    chave: str
    qr: str


class CodigosRecuperacao(BaseModel):
    codigos: list[str]


# Dados da loja


TextoLongo = Annotated[str, StringConstraints(strip_whitespace=True, max_length=30000)]


class ContatosLoja(Saida):
    razao_social: _texto(150, 0) = ""
    cnpj: Annotated[str, AfterValidator(_cnpj)] = ""
    whatsapp: Annotated[str, AfterValidator(lambda v: _telefone(v) if v.strip() else "")] = ""
    email: Annotated[str, AfterValidator(_email_ou_vazio)] = ""
    instagram: Annotated[str, AfterValidator(_perfil_social(30))] = ""
    facebook: Annotated[str, AfterValidator(_perfil_social(50))] = ""
    endereco: _texto(250, 0) = ""
    horario: _texto(150, 0) = ""


class ConfiguracaoLojaDados(ContatosLoja):
    privacidade: TextoLongo = ""
    trocas: TextoLongo = ""
    entrega: TextoLongo = ""


class LinkPagina(BaseModel):
    slug: str
    titulo: str


class LojaOut(ContatosLoja):
    paginas: list[LinkPagina]


class PaginaTexto(LinkPagina):
    texto: str


# Cópia dos dados da cliente (LGPD)


class ItemExportado(BaseModel):
    produto: str
    variacao: str
    quantidade: int


class DadosExportados(BaseModel):
    nome: str
    email: str
    telefone: str | None
    cpf: str | None
    conta_criada_em: datetime
    email_confirmado_em: datetime | None
    entra_com_google: bool
    enderecos: list[EnderecoOut]
    carrinho: list[ItemExportado]
