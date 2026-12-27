import Link from "next/link";
import { mascaraCnpj, mascaraTelefone } from "@/lib/formato";
import type { Categoria, DadosLoja } from "@/lib/tipos";
import { Logo } from "./logo";

export function Rodape({ categorias, loja }: { categorias: Categoria[]; loja: DadosLoja | null }) {
  const contatos = loja
    ? [
        loja.whatsapp && { href: `https://wa.me/55${loja.whatsapp}`, rotulo: `WhatsApp ${mascaraTelefone(loja.whatsapp).replace("-", "\u2011")}` },
        loja.email && { href: `mailto:${loja.email}`, rotulo: loja.email },
        loja.instagram && { href: `https://www.instagram.com/${loja.instagram}`, rotulo: `Instagram @${loja.instagram}` },
        loja.facebook && { href: `https://www.facebook.com/${loja.facebook}`, rotulo: "Facebook" },
      ].filter((c) => !!c)
    : [];
  const empresa = [loja?.razao_social, loja?.cnpj && `CNPJ ${mascaraCnpj(loja.cnpj)}`].filter(Boolean).join(", ");

  return (
    <footer className="mt-24 bg-cacau text-areia">
      <div className="largura grid gap-10 py-14 sm:grid-cols-2 lg:grid-cols-[1.6fr_1fr_1fr_1.2fr]">
        <div>
          <Logo className="text-branco" />
          <p className="mt-4 max-w-xs">Beleza, cuidado e confiança para todas as suas versões.</p>
          {loja?.endereco && <p className="mt-4 max-w-xs text-sm">{loja.endereco}</p>}
          {loja?.horario && <p className="mt-1 max-w-xs text-sm">{loja.horario}</p>}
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
          titulo={loja?.paginas.length ? "Conta e ajuda" : "Sua conta"}
          links={[
            { href: "/conta", rotulo: "Minha conta" },
            { href: "/carrinho", rotulo: "Carrinho" },
            ...(loja?.paginas ?? []).map((p) => ({ href: `/politicas/${p.slug}`, rotulo: p.titulo })),
          ]}
        />
        {contatos.length > 0 && <Coluna titulo="Fale com a gente" links={contatos} />}
      </div>
      <p className="largura border-t border-cafe py-6 text-sm">
        © {new Date().getFullYear()} Janine Cosméticos
        {empresa && `. ${empresa}`}
      </p>
    </footer>
  );
}

const estilo = "inline-block py-1.5 wrap-anywhere hover:text-branco hover:underline";

function Coluna({ titulo, links }: { titulo: string; links: { href: string; rotulo: string }[] }) {
  return (
    <nav aria-label={titulo}>
      <h2 className="text-lg text-branco">{titulo}</h2>
      <ul className="mt-2">
        {links.map((l) => (
          <li key={l.href}>
            {l.href.startsWith("/") ? (
              <Link href={l.href} className={estilo}>
                {l.rotulo}
              </Link>
            ) : (
              <a href={l.href} rel="noopener" className={estilo}>
                {l.rotulo}
              </a>
            )}
          </li>
        ))}
      </ul>
    </nav>
  );
}
