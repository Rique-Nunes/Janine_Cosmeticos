import Link from "next/link";
import type { Categoria } from "@/lib/tipos";
import { Logo } from "./logo";

export function Rodape({ categorias }: { categorias: Categoria[] }) {
  return (
    <footer className="mt-24 bg-cacau text-areia">
      <div className="largura grid gap-10 py-14 sm:grid-cols-2 md:grid-cols-[2fr_1fr_1fr]">
        <div>
          <Logo className="text-branco" />
          <p className="mt-4 max-w-xs">Beleza, cuidado e confiança para todas as suas versões.</p>
        </div>
        <Coluna
          titulo="Comprar"
          links={[
            { href: "/produtos", rotulo: "Todos os produtos" },
            { href: "/ofertas", rotulo: "Ofertas" },
            ...categorias.map((c) => ({ href: `/categoria/${c.slug}`, rotulo: c.nome })),
          ]}
        />
        <Coluna
          titulo="Sua conta"
          links={[
            { href: "/conta", rotulo: "Minha conta" },
            { href: "/carrinho", rotulo: "Carrinho" },
          ]}
        />
      </div>
      <p className="largura border-t border-cafe py-6 text-sm">© {new Date().getFullYear()} Janine Cosméticos</p>
    </footer>
  );
}

function Coluna({ titulo, links }: { titulo: string; links: { href: string; rotulo: string }[] }) {
  return (
    <nav aria-label={titulo}>
      <h2 className="text-lg text-branco">{titulo}</h2>
      <ul className="mt-2">
        {links.map((l) => (
          <li key={l.href}>
            <Link href={l.href} className="inline-block py-1.5 hover:text-branco hover:underline">
              {l.rotulo}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
