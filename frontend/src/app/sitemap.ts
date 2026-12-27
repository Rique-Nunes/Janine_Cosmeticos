import type { MetadataRoute } from "next";
import { lerCategorias, lerLoja, lerProdutos } from "@/lib/api-servidor";
import { URL_SITE } from "@/lib/site";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const caminhos = ["/", "/produtos", "/ofertas"];
  caminhos.push(...(await lerCategorias()).map((c) => `/categoria/${c.slug}`));
  caminhos.push(...((await lerLoja())?.paginas ?? []).map((p) => `/politicas/${p.slug}`));
  for (let pagina = 1, paginas = 1; pagina <= paginas; pagina++) {
    const r = await lerProdutos({ por_pagina: "48", ordenacao: "nome", pagina: String(pagina) });
    paginas = r.paginas;
    caminhos.push(...r.itens.map((p) => `/produto/${p.slug}`));
  }
  return caminhos.map((c) => ({ url: URL_SITE + c }));
}
