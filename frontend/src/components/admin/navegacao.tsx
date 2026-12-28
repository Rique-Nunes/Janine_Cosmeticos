"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Boxes, ExternalLink, LayoutGrid, LogOut, Package, Store, Tags } from "lucide-react";
import { api } from "@/lib/api";
import { irComCargaCompleta } from "@/lib/navegar";
import { Logo } from "../logo";

const LINKS = [
  { href: "/admin", rotulo: "Início", Icone: LayoutGrid },
  { href: "/admin/produtos", rotulo: "Produtos", Icone: Package },
  { href: "/admin/categorias", rotulo: "Categorias", Icone: Tags },
  { href: "/admin/estoque", rotulo: "Estoque", Icone: Boxes },
  { href: "/admin/loja", rotulo: "Loja", Icone: Store },
];

export function Navegacao({ nome }: { nome: string }) {
  const caminho = usePathname();
  const ativo = (href: string) => (href === "/admin" ? caminho === href : caminho.startsWith(href));

  async function sair() {
    await api("/auth/logout", { metodo: "POST" }).catch(() => undefined);
    irComCargaCompleta("/admin/entrar");
  }

  const acao = "flex min-h-11 items-center gap-3 rounded-xl px-3 hover:bg-cafe";
  return (
    <header className="bg-cacau text-areia lg:sticky lg:top-0 lg:flex lg:h-dvh lg:w-60 lg:flex-col lg:p-5">
      <div className="flex items-center justify-between px-4 pt-3 lg:block lg:px-3 lg:pt-1">
        <Logo className="text-branco" />
        <div className="flex lg:hidden">
          <Link href="/" aria-label="Ver loja" className={acao}>
            <ExternalLink aria-hidden className="size-5" />
          </Link>
          <button type="button" onClick={sair} aria-label="Sair" className={acao}>
            <LogOut aria-hidden className="size-5" />
          </button>
        </div>
      </div>
      <nav aria-label="Administração" className="mt-1 px-2 pb-2 lg:mt-9 lg:px-0">
        <ul className="flex justify-between gap-1 sm:justify-start lg:flex-col">
          {LINKS.map(({ href, rotulo, Icone }) => (
            <li key={href}>
              <Link
                href={href}
                aria-current={ativo(href) ? "page" : undefined}
                className={`${acao} transition-colors max-sm:px-2 max-sm:text-sm aria-[current=page]:bg-coral aria-[current=page]:font-semibold aria-[current=page]:text-cacau`}
              >
                <Icone aria-hidden className="hidden size-5 sm:block" />
                {rotulo}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      <div className="mt-auto hidden lg:block">
        <p className="truncate px-3 pb-2 text-sm">{nome}</p>
        <Link href="/" className={acao}>
          <ExternalLink aria-hidden className="size-5" /> Ver loja
        </Link>
        <button type="button" onClick={sair} className={`${acao} w-full`}>
          <LogOut aria-hidden className="size-5" /> Sair
        </button>
      </div>
    </header>
  );
}
