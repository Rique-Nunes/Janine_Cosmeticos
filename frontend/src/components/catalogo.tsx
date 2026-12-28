import Link from "next/link";
import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { ler, lerCategorias, lerProdutos } from "@/lib/api-servidor";
import { plural, reais } from "@/lib/formato";
import { GradeProdutos } from "./card-produto";
import { BotaoFiltros, FiltrosLaterais, Ordenar } from "./filtros";
import { SinalNavegacao } from "./sinal-navegacao";

export type Busca = Record<string, string | string[] | undefined>;

const ORDENACOES = ["recentes", "menor_preco", "maior_preco", "nome"];

const um = (v: string | string[] | undefined) => (Array.isArray(v) ? v[0] : v)?.trim() ?? "";
const varios = (v: string | string[] | undefined) => (v === undefined ? [] : [v].flat().filter(Boolean));

/** Lê o endereço e descarta valores inválidos, para um link torto não virar erro. */
function lerFiltros(busca: Busca) {
  const preco = (v: string) => {
    const n = Number(v.replace(",", "."));
    return v && Number.isFinite(n) && n >= 0 && n < 1e8 ? n.toFixed(2) : "";
  };
  const pagina = Math.trunc(Number(um(busca.pagina)));
  const ordenacao = um(busca.ordenacao);
  return {
    busca: um(busca.busca).slice(0, 100),
    marca: varios(busca.marca).slice(0, 30),
    preco_min: preco(um(busca.preco_min)),
    preco_max: preco(um(busca.preco_max)),
    ordenacao: ORDENACOES.includes(ordenacao) ? ordenacao : "recentes",
    pagina: pagina >= 1 && pagina <= 10000 ? pagina : 1,
  };
}

export async function Catalogo({
  titulo,
  descricao,
  base,
  busca,
  categoria,
  ofertas = false,
}: {
  titulo: string;
  descricao?: string;
  base: string;
  busca: Busca;
  categoria?: string;
  ofertas?: boolean;
}) {
  const filtros = lerFiltros(busca);

  const naUrl = new URLSearchParams();
  if (filtros.busca) naUrl.set("busca", filtros.busca);
  filtros.marca.forEach((m) => naUrl.append("marca", m));
  if (filtros.preco_min) naUrl.set("preco_min", filtros.preco_min);
  if (filtros.preco_max) naUrl.set("preco_max", filtros.preco_max);
  if (filtros.ordenacao !== "recentes") naUrl.set("ordenacao", filtros.ordenacao);

  const consulta = new URLSearchParams(naUrl);
  consulta.set("pagina", String(filtros.pagina));
  if (categoria) consulta.set("categoria", categoria);
  if (ofertas) consulta.set("ofertas", "true");

  const [resultado, marcas, categorias] = await Promise.all([
    lerProdutos(consulta),
    ler<string[]>(`/marcas${categoria ? `?categoria=${encodeURIComponent(categoria)}` : ""}`),
    lerCategorias(),
  ]);

  const linkPagina = (n: number) => {
    const p = new URLSearchParams(naUrl);
    if (n > 1) p.set("pagina", String(n));
    return p.size ? `${base}?${p}` : base;
  };
  const limpar = filtros.busca ? `${base}?${new URLSearchParams({ busca: filtros.busca })}` : base;
  const ativos = filtros.marca.length + (filtros.preco_min || filtros.preco_max ? 1 : 0);

  // Cada etiqueta leva ao mesmo endereço sem aquele filtro.
  const sem = (...pares: [string, string?][]) => {
    const p = new URLSearchParams(naUrl);
    pares.forEach(([nome, valor]) => p.delete(nome, valor));
    return p.size ? `${base}?${p}` : base;
  };
  const { preco_min: de, preco_max: ate } = filtros;
  const etiquetas = filtros.marca.map((m) => ({ rotulo: m, href: sem(["marca", m]) }));
  if (de || ate) {
    etiquetas.push({
      rotulo: de && ate ? `${reais(de)} a ${reais(ate)}` : de ? `A partir de ${reais(de)}` : `Até ${reais(ate)}`,
      href: sem(["preco_min"], ["preco_max"]),
    });
  }
  const propsFiltros = {
    base,
    limpar,
    ativos,
    marcas: marcas ?? [],
    valores: filtros,
    categorias,
    categoriaAtual: categoria,
  };

  return (
    <div className="group/catalogo largura pt-10 md:pt-14">
      <h1 className="text-3xl wrap-anywhere sm:text-4xl md:text-5xl">
        {filtros.busca ? <>Resultados para “{filtros.busca}”</> : titulo}
      </h1>
      {!filtros.busca && descricao && <p className="mt-3 text-lg text-suave">{descricao}</p>}

      <div className="mt-8 grid gap-x-10 gap-y-6 lg:grid-cols-[15rem_minmax(0,1fr)]">
        <FiltrosLaterais key={`lateral ${naUrl}`} {...propsFiltros} />
        <div className="min-w-0">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
            <p role="status" className="text-suave max-lg:order-last max-lg:w-full">
              {plural(resultado.total, "produto", "produtos")}
            </p>
            <BotaoFiltros key={`painel ${naUrl}`} {...propsFiltros} />
            {resultado.total > 1 && <Ordenar valor={filtros.ordenacao} />}
          </div>
          {etiquetas.length > 0 && (
            <ul aria-label="Filtros aplicados" className="mb-6 flex flex-wrap gap-2">
              {etiquetas.map((e) => (
                <li key={e.rotulo}>
                  <Link
                    href={e.href}
                    scroll={false}
                    aria-label={`Remover filtro ${e.rotulo}`}
                    className="flex min-h-10 items-center gap-1.5 rounded-full bg-areia py-1.5 pr-3 pl-4 text-[0.9375rem] transition-colors hover:bg-linha"
                  >
                    {e.rotulo} <X aria-hidden className="size-4" />
                    <SinalNavegacao />
                  </Link>
                </li>
              ))}
            </ul>
          )}
          <div className="transition-opacity group-has-data-pendente/catalogo:opacity-50">
          {resultado.total > 0 ? (
            <GradeProdutos produtos={resultado.itens} />
          ) : (
            <div className="cartao px-6 py-14 text-center">
              <h2 className="text-2xl">Nada por aqui</h2>
              <p className="mt-2 text-suave">
                {ativos ? "Nenhum produto combina com esses filtros." : "Tente outra palavra ou veja o catálogo todo."}
              </p>
              <Link href={ativos ? limpar : "/produtos"} className="botao botao-escuro mt-6">
                {ativos ? "Limpar filtros" : "Ver todos os produtos"}
              </Link>
            </div>
          )}
          </div>
          {resultado.paginas > 1 && (
            <nav aria-label="Páginas" className="mt-14 flex items-center justify-center gap-4">
              <Seta href={linkPagina(resultado.pagina - 1)} ativo={resultado.pagina > 1} rotulo="Página anterior">
                <ChevronLeft aria-hidden className="size-5" />
              </Seta>
              <span>
                Página {resultado.pagina} de {resultado.paginas}
              </span>
              <Seta
                href={linkPagina(resultado.pagina + 1)}
                ativo={resultado.pagina < resultado.paginas}
                rotulo="Próxima página"
              >
                <ChevronRight aria-hidden className="size-5" />
              </Seta>
            </nav>
          )}
        </div>
      </div>
    </div>
  );
}

function Seta({
  href,
  ativo,
  rotulo,
  children,
}: {
  href: string;
  ativo: boolean;
  rotulo: string;
  children: React.ReactNode;
}) {
  const estilo = "grid size-11 place-items-center rounded-full border border-linha";
  if (!ativo) return <span className={`${estilo} opacity-40`}>{children}</span>;
  return (
    <Link href={href} aria-label={rotulo} className={`${estilo} bg-branco hover:border-cafe`}>
      {children}
      <SinalNavegacao />
    </Link>
  );
}
