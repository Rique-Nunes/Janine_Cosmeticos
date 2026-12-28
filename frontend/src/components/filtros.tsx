"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useRef, useTransition } from "react";
import { SlidersHorizontal, X } from "lucide-react";
import type { Categoria } from "@/lib/tipos";

type Valores = {
  busca: string;
  marca: string[];
  preco_min: string;
  preco_max: string;
  ordenacao: string;
};

type Props = {
  base: string;
  limpar: string;
  ativos: number;
  marcas: string[];
  valores: Valores;
  categorias: Categoria[];
  categoriaAtual?: string;
};

/** Coluna fixa, em telas largas. */
export function FiltrosLaterais(props: Props) {
  return (
    <aside aria-label="Filtros" className="hidden lg:block">
      <Formulario {...props} />
    </aside>
  );
}

/** Botão que abre os filtros em um painel, em telas menores. */
export function BotaoFiltros(props: Props) {
  const painel = useRef<HTMLDialogElement>(null);
  return (
    <>
      <button
        type="button"
        onClick={() => painel.current?.showModal()}
        className="botao botao-claro lg:hidden"
      >
        <SlidersHorizontal aria-hidden className="size-4" />
        Filtrar{props.ativos > 0 && ` (${props.ativos})`}
      </button>
      <dialog
        ref={painel}
        aria-label="Filtros"
        onClick={(e) => e.target === e.currentTarget && e.currentTarget.close()}
        className="folha painel-movel mx-auto mt-auto mb-0 max-h-[85dvh] w-full max-w-xl rounded-t-3xl bg-creme text-cacau"
      >
        <div className="px-6 pt-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-2xl">Filtrar</h2>
            <button
              type="button"
              onClick={() => painel.current?.close()}
              aria-label="Fechar filtros"
              className="grid size-11 place-items-center rounded-full hover:bg-areia"
            >
              <X aria-hidden className="size-6" />
            </button>
          </div>
          <Formulario {...props} aoAplicar={() => painel.current?.close()} />
        </div>
      </dialog>
    </>
  );
}

function Formulario({
  base,
  limpar,
  ativos,
  marcas,
  valores,
  categorias,
  categoriaAtual,
  aoAplicar,
}: Props & { aoAplicar?: () => void }) {
  const router = useRouter();
  const [pendente, iniciar] = useTransition();

  function aplicar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const parametros = new URLSearchParams();
    for (const [nome, valor] of new FormData(e.currentTarget)) {
      if (typeof valor === "string" && valor) parametros.append(nome, valor);
    }
    aoAplicar?.();
    iniciar(() => router.push(parametros.size ? `${base}?${parametros}` : base));
  }

  return (
    <div className="space-y-7" data-pendente={pendente || undefined}>
      <nav aria-label="Filtrar por categoria">
        <h3 className="mb-1.5 text-lg">Categorias</h3>
        <ul>
          {categorias.map((c) => (
            <li key={c.id}>
              <Link
                href={`/categoria/${c.slug}`}
                onClick={aoAplicar}
                aria-current={c.slug === categoriaAtual ? "page" : undefined}
                className="flex justify-between py-1.5 hover:underline aria-[current=page]:font-semibold aria-[current=page]:text-brasa"
              >
                {c.nome} <span className="text-suave">{c.total_produtos}</span>
              </Link>
            </li>
          ))}
        </ul>
      </nav>

      <form action={base} onSubmit={aplicar} className="space-y-7">
        {valores.busca && <input type="hidden" name="busca" value={valores.busca} />}
        {valores.ordenacao !== "recentes" && (
          <input type="hidden" name="ordenacao" value={valores.ordenacao} />
        )}
        {marcas.length > 1 && (
          <fieldset>
            <legend className="mb-1.5 font-titulo text-lg font-semibold">Marcas</legend>
            <div className="max-h-64 overflow-y-auto">
              {marcas.map((m) => (
                <label key={m} className="flex items-center gap-3 py-1.5">
                  <input
                    type="checkbox"
                    name="marca"
                    value={m}
                    defaultChecked={valores.marca.includes(m)}
                    className="size-5 shrink-0 accent-cacau"
                  />
                  {m}
                </label>
              ))}
            </div>
          </fieldset>
        )}
        <fieldset>
          <legend className="mb-2 font-titulo text-lg font-semibold">Preço (R$)</legend>
          <div className="flex items-center gap-2">
            <CampoPreco nome="preco_min" rotulo="Preço mínimo" exemplo="De" valor={valores.preco_min} />
            <CampoPreco nome="preco_max" rotulo="Preço máximo" exemplo="Até" valor={valores.preco_max} />
          </div>
        </fieldset>
        <div
          className={`flex flex-wrap items-center gap-4 ${aoAplicar ? "sticky bottom-0 -mx-6 border-t border-linha bg-creme px-6 py-4" : ""}`}
        >
          <button className={`botao botao-escuro ${aoAplicar ? "flex-1" : ""}`}>Aplicar</button>
          {ativos > 0 && (
            <Link href={limpar} onClick={aoAplicar} className="link py-2 text-[0.9375rem]">
              Limpar
            </Link>
          )}
        </div>
      </form>
    </div>
  );
}

function CampoPreco(p: { nome: string; rotulo: string; exemplo: string; valor: string }) {
  return (
    <input
      type="number"
      name={p.nome}
      aria-label={p.rotulo}
      placeholder={p.exemplo}
      min="0"
      step="0.01"
      inputMode="decimal"
      defaultValue={p.valor && String(Number(p.valor))}
      className="entrada min-w-0"
    />
  );
}

export function Ordenar({ valor }: { valor: string }) {
  const router = useRouter();
  const caminho = usePathname();
  const atual = useSearchParams();
  const [pendente, iniciar] = useTransition();

  function mudar(ordenacao: string) {
    const parametros = new URLSearchParams(atual);
    parametros.delete("pagina");
    parametros.set("ordenacao", ordenacao);
    iniciar(() => router.push(`${caminho}?${parametros}`, { scroll: false }));
  }

  return (
    <label data-pendente={pendente || undefined} className="flex items-center gap-2 text-[0.9375rem]">
      <span className="max-sm:sr-only">Ordenar</span>
      <select value={valor} onChange={(e) => mudar(e.target.value)} className="entrada w-auto">
        <option value="recentes">Mais recentes</option>
        <option value="menor_preco">Menor preço</option>
        <option value="maior_preco">Maior preço</option>
        <option value="nome">Nome</option>
      </select>
    </label>
  );
}
