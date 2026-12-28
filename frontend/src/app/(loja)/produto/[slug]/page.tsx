import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ChevronRight, MessageCircle } from "lucide-react";
import { GradeProdutos } from "@/components/card-produto";
import { Compra } from "@/components/compra";
import { Galeria } from "@/components/galeria";
import { lerLoja, lerProduto } from "@/lib/api-servidor";
import { URL_SITE } from "@/lib/site";
import type { Produto } from "@/lib/tipos";

type Props = { params: Promise<{ slug: string }> };

const buscar = async (params: Props["params"]) => (await lerProduto((await params).slug)) ?? notFound();

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const p = await buscar(params);
  const description = p.descricao.slice(0, 160) || `${p.nome}, ${p.marca}`;
  return {
    title: `${p.nome} ${p.marca}`,
    description,
    alternates: { canonical: `/produto/${p.slug}` },
    openGraph: { title: p.nome, description, images: p.imagens[0] ?? "/opengraph-image" },
  };
}

function dadosEstruturados(p: Produto) {
  const precos = p.variacoes.map((v) => Number(v.preco));
  const dados = {
    "@context": "https://schema.org",
    "@type": "Product",
    name: p.nome,
    description: p.descricao,
    brand: { "@type": "Brand", name: p.marca },
    image: p.imagens.map((i) => URL_SITE + i),
    offers: {
      "@type": "AggregateOffer",
      priceCurrency: "BRL",
      lowPrice: Math.min(...precos).toFixed(2),
      highPrice: Math.max(...precos).toFixed(2),
      offerCount: precos.length,
      availability: p.variacoes.some((v) => v.estoque > 0)
        ? "https://schema.org/InStock"
        : "https://schema.org/OutOfStock",
    },
  };
  // Escapa "<" para o texto do produto não conseguir fechar a tag <script>.
  return JSON.stringify(dados).replaceAll("<", "\\u003c");
}

export default async function PaginaProduto({ params }: Props) {
  const [produto, loja] = await Promise.all([buscar(params), lerLoja()]);
  const pergunta = `Olá! Tenho uma dúvida sobre ${produto.nome}: ${URL_SITE}/produto/${produto.slug}`;
  return (
    <div className="largura pt-6 md:pt-8">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: dadosEstruturados(produto) }} />
      <nav aria-label="Você está em" className="mb-5 text-sm text-suave">
        <ol className="flex flex-wrap items-center gap-1.5">
          <li>
            <Link href="/" className="inline-block py-1 hover:underline">
              Início
            </Link>
          </li>
          <ChevronRight aria-hidden className="size-4" />
          <li>
            <Link href={`/categoria/${produto.categoria.slug}`} className="inline-block py-1 hover:underline">
              {produto.categoria.nome}
            </Link>
          </li>
        </ol>
      </nav>

      <div className="grid gap-8 md:grid-cols-2 md:gap-12 lg:grid-cols-[1.150fr_1fr] lg:gap-16">
        <Galeria nome={produto.nome} imagens={produto.imagens} categoria={produto.categoria.nome} />
        <div className="md:py-4">
          <p className="text-suave">{produto.marca}</p>
          <h1 className="mt-2 text-3xl wrap-anywhere sm:text-4xl lg:text-5xl">{produto.nome}</h1>
          <Compra key={produto.id} variacoes={produto.variacoes} />
          {loja?.whatsapp && (
            <a
              href={`https://wa.me/55${loja.whatsapp}?text=${encodeURIComponent(pergunta)}`}
              target="_blank"
              rel="noopener"
              className="link mt-5 inline-flex items-center gap-2 py-2"
            >
              <MessageCircle aria-hidden className="size-5" /> Tirar dúvida pelo WhatsApp
            </a>
          )}
          {produto.descricao && (
            <section className="mt-9 border-t border-linha pt-7">
              <h2 className="text-xl">Sobre o produto</h2>
              <p className="mt-3 max-w-prose leading-relaxed whitespace-pre-line">{produto.descricao}</p>
            </section>
          )}
        </div>
      </div>

      {produto.relacionados.length > 0 && (
        <section className="mt-20 md:mt-28">
          <h2 className="mb-7 text-3xl">Mais em {produto.categoria.nome}</h2>
          <GradeProdutos produtos={produto.relacionados} />
        </section>
      )}
    </div>
  );
}
