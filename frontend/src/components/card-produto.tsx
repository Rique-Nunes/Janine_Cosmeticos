import Image from "next/image";
import Link from "next/link";
import { reais } from "@/lib/formato";
import type { ProdutoCard } from "@/lib/tipos";
import { ArteProduto } from "./arte-produto";
import { SinalNavegacao } from "./sinal-navegacao";

const TAMANHOS = "(min-width: 1280px) 290px, (min-width: 768px) 33vw, 50vw";

export function CardProduto({ produto }: { produto: ProdutoCard }) {
  return (
    <article className="group relative flex flex-col">
      <div className="relative aspect-[4/5] overflow-hidden rounded-cartao bg-areia">
        {produto.imagem ? (
          <Image
            src={produto.imagem}
            alt=""
            fill
            sizes={TAMANHOS}
            className="object-cover transition-transform duration-500 group-hover:scale-[1.030]"
          />
        ) : (
          <ArteProduto
            categoria={produto.categoria}
            className="size-full transition-transform duration-500 group-hover:scale-[1.030]"
          />
        )}
        {produto.esgotado ? (
          <Selo className="bg-branco text-cacau">Esgotado</Selo>
        ) : (
          produto.preco_original && <Selo className="bg-coral text-cacau">Oferta</Selo>
        )}
      </div>
      <p className="mt-3 text-sm text-suave">{produto.marca}</p>
      <h3 className="mt-0.5 font-sans text-base font-medium tracking-normal">
        <Link
          href={`/produto/${produto.slug}`}
          className="after:absolute after:inset-0 after:rounded-cartao focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:outline-offset-4 focus-visible:after:outline-brasa"
        >
          {produto.nome}
          <SinalNavegacao />
        </Link>
      </h3>
      <p className="mt-1.5 flex flex-wrap items-baseline gap-x-2">
        <span className="font-semibold">
          {produto.a_partir_de && <span className="text-sm font-normal text-suave">a partir de </span>}
          {reais(produto.preco)}
        </span>
        {produto.preco_original && (
          <s className="text-sm text-suave">
            <span className="sr-only">Preço anterior: </span>
            {reais(produto.preco_original)}
          </s>
        )}
      </p>
    </article>
  );
}

function Selo({ className, children }: { className: string; children: React.ReactNode }) {
  return (
    <span className={`absolute top-3 left-3 rounded-full px-3 py-1 text-xs font-semibold ${className}`}>
      {children}
    </span>
  );
}

/** Com `quatro`, usa 2 ou 4 colunas, para vitrines de 4 ou 8 itens não deixarem buracos. */
export function GradeProdutos({ produtos, quatro = false }: { produtos: ProdutoCard[]; quatro?: boolean }) {
  return (
    <ul className={`grid grid-cols-2 gap-x-4 gap-y-9 md:gap-x-6 ${quatro ? "lg:grid-cols-4" : "md:grid-cols-3 xl:grid-cols-4"}`}>
      {produtos.map((p) => (
        <li key={p.id} className="surgir">
          <CardProduto produto={p} />
        </li>
      ))}
    </ul>
  );
}
