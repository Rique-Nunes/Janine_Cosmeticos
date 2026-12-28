import Image from "next/image";
import Link from "next/link";
import { ArrowDown, ArrowRight } from "lucide-react";
import fotoVitrine from "@/assets/vitrine-beleza.webp";
import { ArteProduto } from "@/components/arte-produto";
import { GradeProdutos } from "@/components/card-produto";
import { SinalNavegacao } from "@/components/sinal-navegacao";
import { lerCategorias, lerProdutos } from "@/lib/api-servidor";

export default async function Inicio() {
  const [categorias, destaques, ofertas] = await Promise.all([
    lerCategorias(),
    lerProdutos({ destaque: "true", por_pagina: "8" }),
    lerProdutos({ ofertas: "true", por_pagina: "4" }),
  ]);
  // Sem destaques marcados no painel, mostra os mais recentes.
  const vitrine = destaques.total > 0 ? destaques : await lerProdutos({ por_pagina: "8" });

  return (
    <>
      <section className="largura pt-5 sm:pt-7">
        <div className="grid overflow-hidden rounded-[1.75rem] bg-petala md:grid-cols-[0.95fr_1.05fr] md:rounded-[2.25rem]">
          <div className="self-center p-7 sm:p-10 lg:p-14 xl:p-16">
            <h1 className="max-w-[12ch] text-[clamp(2.65rem,5.25vw,5rem)] leading-[0.98] font-bold tracking-[-0.055em]">
              Beleza no seu ritmo
            </h1>
            <p className="entrar mt-5 max-w-[36ch] leading-relaxed text-suave sm:text-lg [--atraso:80ms]">
              Maquiagem, perfumes e cuidados para as pequenas e grandes ocasiões do dia.
            </p>
            <div className="entrar mt-7 flex flex-wrap items-center gap-x-5 gap-y-2 [--atraso:160ms]">
              <Link href="/produtos" className="botao botao-vinho group">
                Explorar produtos <ArrowRight aria-hidden className="size-4 transition-transform group-hover:translate-x-1" />
                <SinalNavegacao />
              </Link>
              {categorias.length > 0 && (
                <a href="#categorias" className="group inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-vinho hover:underline">
                  Ver categorias <ArrowDown aria-hidden className="size-4 motion-safe:transition-transform motion-safe:group-hover:translate-y-0.5" />
                </a>
              )}
            </div>
          </div>
          <div className="relative min-h-56 bg-petala sm:min-h-72 md:min-h-100">
            <Image src={fotoVitrine} alt="" fill preload sizes="(min-width: 1280px) 630px, (min-width: 768px) 53vw, 100vw" className="object-cover" />
          </div>
        </div>
      </section>

      {categorias.length > 0 && (
        <section id="categorias" aria-labelledby="titulo-categorias" tabIndex={-1} className="largura faixa-vitrine">
          <h2 id="titulo-categorias" className="text-3xl md:text-4xl">Explore por categoria</h2>
          <ul className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            {categorias.map((c) => (
              <li key={c.id} className="surgir min-w-0">
                <Link href={`/categoria/${c.slug}`} className="group flex h-full flex-col overflow-hidden rounded-cartao border border-linha bg-branco transition-colors hover:border-vinho/40">
                  <ArteProduto
                    categoria={c.nome}
                    inteira
                    className="h-28 w-full transition-[filter] group-hover:brightness-105 lg:h-34"
                  />
                  <span className="flex min-h-13 items-center justify-between gap-2 px-3 py-2 font-titulo text-base font-semibold wrap-anywhere sm:px-4 sm:text-lg">
                    {c.nome}
                    <ArrowRight aria-hidden className="size-4 shrink-0 text-vinho transition-transform group-hover:translate-x-0.5" />
                  </span>
                  <SinalNavegacao />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="largura faixa-vitrine">
        <TituloSecao titulo={destaques.total > 0 ? "Destaques" : "Novidades"} href="/produtos" />
        {vitrine.total > 0 ? (
          <GradeProdutos produtos={vitrine.itens} quatro />
        ) : (
          <p className="cartao p-8 text-suave">Os produtos chegam em breve. Volte logo!</p>
        )}
      </section>

      {ofertas.total > 0 && (
        <section className="faixa-vitrine bg-petala/60 py-10 md:py-16">
          <div className="largura">
            <TituloSecao titulo="Ofertas" href="/ofertas" />
            <GradeProdutos produtos={ofertas.itens} quatro />
          </div>
        </section>
      )}
    </>
  );
}

function TituloSecao({ titulo, href }: { titulo: string; href: string }) {
  return (
    <div className="mb-7 flex items-end justify-between gap-4">
      <h2 className="text-3xl md:text-4xl">{titulo}</h2>
      <Link href={href} className="inline-flex min-h-11 shrink-0 items-center gap-1.5 text-sm font-semibold text-vinho hover:underline">
        Ver tudo<span className="sr-only"> em {titulo}</span><ArrowRight aria-hidden className="size-4" />
        <SinalNavegacao />
      </Link>
    </div>
  );
}
