import type { components } from "./api-tipos";

type S = components["schemas"];

export type Usuario = S["UsuarioOut"];
export type Endereco = S["EnderecoOut"];
export type Categoria = S["CategoriaOut"];
export type ProdutoCard = S["ProdutoCard"];
export type Produto = S["ProdutoOut"];
export type Variacao = S["VariacaoOut"];
export type PaginaProdutos = S["PaginaProdutos"];
export type Carrinho = S["CarrinhoOut"];
export type CarrinhoItem = S["CarrinhoItemOut"];

export type DadosLoja = S["LojaOut"];
export type PaginaTexto = S["PaginaTexto"];
export type ConfiguracaoLoja = S["ConfiguracaoLojaDados"];

export type DoisFatores = S["DoisFatoresOut"];
export type ConfiguracaoDoisFatores = S["ConfiguracaoDoisFatores"];

export type CategoriaAdmin = S["CategoriaAdminOut"];
export type ProdutoAdmin = S["ProdutoAdminOut"];
export type PaginaProdutosAdmin = S["PaginaProdutosAdmin"];
export type Imagem = S["ImagemOut"];
export type EstoqueLinha = S["EstoqueLinha"];
export type Movimentacao = S["MovimentacaoOut"];
export type PaginaMovimentacoes = S["PaginaMovimentacoes"];
export type TipoMovimentacao = S["TipoMovimentacao"];
export type Dashboard = S["DashboardOut"];
