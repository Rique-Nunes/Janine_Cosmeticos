import "server-only";
import { cache } from "react";
import { connection } from "next/server";
import type { Categoria, PaginaProdutos, Produto } from "./tipos";

const API = process.env.API_INTERNAL_URL ?? "http://127.0.0.1:8000";

/** Leitura no servidor. Devolve null para 404 e lança erro nos demais casos. */
export async function ler<T>(caminho: string, cookie?: string): Promise<T | null> {
  await connection();
  const resposta = await fetch(`${API}/api${caminho}`, {
    cache: "no-store",
    headers: cookie ? { cookie } : undefined,
    signal: AbortSignal.timeout(10_000),
  });
  if (resposta.status === 404) return null;
  if (!resposta.ok) throw new Error(`API respondeu ${resposta.status} em ${caminho.split("?")[0]}`);
  return resposta.json();
}

export const lerCategorias = cache(async () => (await ler<Categoria[]>("/categorias")) ?? []);

export const lerProduto = cache((slug: string) =>
  ler<Produto>(`/produtos/${encodeURIComponent(slug)}`),
);

export async function lerProdutos(parametros: URLSearchParams | Record<string, string>) {
  const pagina = await ler<PaginaProdutos>(`/produtos?${new URLSearchParams(parametros)}`);
  return pagina ?? { itens: [], total: 0, pagina: 1, paginas: 1 };
}
