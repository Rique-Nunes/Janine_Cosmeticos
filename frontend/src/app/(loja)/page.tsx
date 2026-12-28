import Link from "next/link";
import { ArrowRight } from "lucide-react";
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

  // Fileiras completas: a vitrine tem 2 ou 4 colunas.
  const completos = vitrine.itens.length >= 4 ? vitrine.itens.length - (vitrine.itens.length % 4) : vitrine.itens.length;

  return (
    <>
      <section className="overflow-hidden bg-coral">
        <div className="largura grid items-center gap-8 py-10 md:py-16 lg:grid-cols-[1.100fr_1fr]">
          <div>
            <h1 className="text-[clamp(2.750rem,7vw,5.500rem)] leading-[0.950] font-bold tracking-[-0.045em]">
              Beleza para todas as suas versões
            </h1>
            <p className="entrar mt-6 max-w-md text-lg [--atraso:80ms]">
              Maquiagem, cabelos, perfumes, cuidados com a pele e aparelhos, escolhidos para o seu dia a dia.
            </p>
            <Link href="/produtos" className="botao botao-escuro group entrar mt-8 [--atraso:160ms]">
              Ver produtos <ArrowRight aria-hidden className="size-4 transition-transform group-hover:translate-x-1" />
              <SinalNavegacao />
            </Link>
          </div>
          <div aria-hidden className="grid h-64 grid-cols-3 gap-3 md:h-80 lg:h-[26rem]">
            <ArteProduto categoria="maquiagem" className="brotar h-full w-full rounded-t-[8rem] rounded-b-[2rem] [--atraso:100ms]" />
            <div className="grid min-h-0 grid-rows-[1fr_1.400fr] gap-3">
              <ArteProduto categoria="cabelos" className="brotar h-full w-full rounded-full [--atraso:200ms]" />
              <ArteProduto categoria="aparelhos" className="brotar h-full w-full rounded-cartao [--atraso:300ms]" />
            </div>
            <ArteProduto categoria="skincare" className="brotar h-full w-full rounded-t-[2rem] rounded-b-[8rem] [--atraso:400ms]" />
          </div>
        </div>
      </section>

      {categorias.length > 0 && (
        <section className="largura mt-14 md:mt-20">
          <h2 className="text-3xl md:text-4xl">O que você procura hoje?</h2>
          <ul className="mt-7 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
            {categorias.map((c) => (
              <li key={c.id} className="surgir last:odd:max-sm:col-span-2">
                <Link href={`/categoria/${c.slug}`} className="group block">
                  <ArteProduto
                    categoria={c.nome}
                    inteira
                    className="h-36 w-full rounded-cartao transition-[border-radius] duration-300 group-hover:rounded-[4.500rem] md:h-44"
                  />
                  <span className="mt-3 block font-titulo text-lg font-semibold">{c.nome}</span>
                  {c.descricao && <span className="block text-sm text-suave">{c.descricao}</span>}
                  <SinalNavegacao />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="largura mt-16 md:mt-24">
        <TituloSecao titulo={destaques.total > 0 ? "Destaques" : "Novidades"} href="/produtos" />
        {vitrine.total > 0 ? (
          <GradeProdutos produtos={vitrine.itens.slice(0, completos)} quatro />
        ) : (
          <p className="cartao p-8 text-suave">Os produtos chegam em breve. Volte logo!</p>
        )}
      </section>

      {ofertas.total > 0 && (
        <section className="mt-16 bg-areia py-14 md:mt-24 md:py-20">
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
      <Link href={href} className="link shrink-0 py-1 text-[0.9375rem]">
        Ver tudo<span className="sr-only"> em {titulo}</span>
      </Link>
    </div>
  );
}
