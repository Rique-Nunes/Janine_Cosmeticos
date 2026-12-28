"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef } from "react";
import { Menu, Search, ShoppingBag, UserRound, X } from "lucide-react";
import type { Categoria } from "@/lib/tipos";
import { useLoja } from "./loja";
import { Logo } from "./logo";
import { SinalNavegacao } from "./sinal-navegacao";

const ICONE = "grid size-11 place-items-center rounded-full hover:bg-areia";

export function Cabecalho({ categorias }: { categorias: Categoria[] }) {
  const { usuario, carrinho } = useLoja();
  const caminho = usePathname();
  const menu = useRef<HTMLDialogElement>(null);
  const quantidade = carrinho?.quantidade ?? 0;

  // A gaveta fecha sozinha ao trocar de página.
  useEffect(() => menu.current?.close(), [caminho]);

  const links = [
    { href: "/produtos", rotulo: "Todos os produtos" },
    ...categorias.map((c) => ({ href: `/categoria/${c.slug}`, rotulo: c.nome })),
    { href: "/ofertas", rotulo: "Ofertas" },
  ];
  const conta = usuario
    ? { href: usuario.papel === "admin" ? "/admin" : "/conta", rotulo: usuario.nome.split(" ")[0] }
    : { href: "/entrar", rotulo: "Entrar" };

  return (
    <header className="sticky top-0 z-40 border-b border-linha bg-creme">
      <div className="largura flex flex-wrap items-center gap-x-2 gap-y-2 py-3 md:flex-nowrap md:gap-x-8">
        <button
          type="button"
          onClick={() => menu.current?.showModal()}
          aria-label="Abrir menu"
          className={`${ICONE} -ml-2.5 md:hidden`}
        >
          <Menu aria-hidden className="size-6" />
        </button>
        <Link href="/" aria-label="Janine Cosméticos, página inicial" className="mr-auto md:mr-0">
          <Logo />
        </Link>

        <div className="order-last w-full md:order-none md:mx-auto md:max-w-xl">
          <Suspense fallback={<Busca />}>
            <BuscaAtual />
          </Suspense>
        </div>

        <Link href={conta.href} className={`${ICONE} md:-mr-6 md:flex md:w-auto md:gap-2 md:px-4`}>
          <UserRound aria-hidden className="size-[1.375rem]" />
          <span className="sr-only max-w-32 truncate text-sm font-medium md:not-sr-only">
            {conta.rotulo}
          </span>
        </Link>
        <Link
          href="/carrinho"
          aria-label={`Carrinho, ${quantidade} ${quantidade === 1 ? "item" : "itens"}`}
          className={`${ICONE} relative -mr-2.5 md:mr-0`}
        >
          <ShoppingBag aria-hidden className="size-[1.375rem]" />
          {quantidade > 0 && (
            <span
              key={quantidade}
              aria-hidden
              className="pular absolute top-0.5 right-0 grid h-5 min-w-5 place-items-center rounded-full bg-coral px-1 text-xs font-bold"
            >
              {quantidade}
            </span>
          )}
        </Link>
      </div>

      <nav aria-label="Categorias" className="largura overflow-x-auto [scrollbar-color:var(--color-linha)_transparent] [scrollbar-width:thin]">
        <ul className="flex w-max items-center gap-1 pt-0.5 pb-2">
          {links.map((l) => (
            <li key={l.href}>
              <Link
                href={l.href}
                aria-current={caminho === l.href ? "page" : undefined}
                className="inline-flex min-h-11 items-center rounded-full px-3 text-sm font-medium whitespace-nowrap transition-colors hover:bg-areia aria-[current=page]:bg-petala aria-[current=page]:text-vinho"
              >
                {l.rotulo}
                <SinalNavegacao />
              </Link>
            </li>
          ))}
        </ul>
      </nav>

      <dialog
        ref={menu}
        aria-label="Menu"
        onClick={(e) => e.target === e.currentTarget && e.currentTarget.close()}
        className="gaveta painel-movel m-0 h-dvh max-h-none w-[min(20rem,85vw)] max-w-none bg-creme text-cacau"
      >
        <div className="flex min-h-full flex-col p-5">
          <div className="flex items-center justify-between">
            <Logo />
            <button
              type="button"
              onClick={() => menu.current?.close()}
              aria-label="Fechar menu"
              className={ICONE}
            >
              <X aria-hidden className="size-6" />
            </button>
          </div>
          <ul className="mt-6 divide-y divide-linha">
            {links.map((l) => (
              <li key={l.href}>
                <Link
                  href={l.href}
                  aria-current={caminho === l.href ? "page" : undefined}
                  className="block py-3.5 font-titulo text-xl font-medium aria-[current=page]:text-brasa"
                >
                  {l.rotulo}
                  <SinalNavegacao />
                </Link>
              </li>
            ))}
          </ul>
          <Link href={conta.href} className="botao botao-escuro mt-8">
            {usuario ? "Minha conta" : "Entrar ou criar conta"}
          </Link>
        </div>
      </dialog>
    </header>
  );
}

/** Mantém na caixa o que foi buscado, para refinar sem digitar tudo de novo. */
function BuscaAtual() {
  const busca = useSearchParams().get("busca") ?? "";
  return <Busca key={busca} inicial={busca} />;
}

function Busca({ inicial = "" }: { inicial?: string }) {
  // Formulário GET comum: funciona mesmo antes do JavaScript carregar.
  return (
    <form action="/produtos" role="search" className="relative">
      <input
        type="search"
        name="busca"
        required
        maxLength={100}
        defaultValue={inicial}
        enterKeyHint="search"
        aria-label="Buscar produtos"
        placeholder="Buscar na loja"
        className="entrada rounded-full border-linha bg-branco pr-14 pl-4"
      />
      <button type="submit" aria-label="Pesquisar" className="absolute inset-y-0 right-0 grid w-12 place-items-center rounded-full text-vinho transition-colors hover:bg-petala">
        <Search aria-hidden className="size-5" />
      </button>
    </form>
  );
}
