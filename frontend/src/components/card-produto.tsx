import Image from "next/image";
import Link from "next/link";
import { reais } from "@/lib/formato";
import type { ProdutoCard } from "@/lib/tipos";
import { ArteProduto } from "./arte-produto";
import { SinalNavegacao } from "./sinal-navegacao";

const TAMANHOS = "(min-width: 1280px) 290px, (min-width: 768px) 33vw, 50vw";

export function CardProduto({ produto }: { produto: ProdutoCard }) {
  return (
    <article className="group relative flex h-full min-w-0 flex-col rounded-cartao border border-linha bg-branco transition-[border-color,box-shadow] hover:border-vinho/30 hover:shadow-md">
      <div className="relative aspect-[4/5] overflow-hidden rounded-t-[calc(var(--radius-cartao)-1px)] bg-areia">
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
          produto.preco_original && <Selo className="bg-vinho text-branco">Oferta</Selo>
        )}
      </div>
      <div className="flex flex-1 flex-col p-3 sm:p-4">
        <p className="text-xs font-medium text-suave wrap-anywhere sm:text-sm">{produto.marca}</p>
        <h3 className="mt-1 font-sans text-sm leading-snug font-semibold tracking-normal wrap-anywhere sm:text-base">
          <Link
            href={`/produto/${produto.slug}`}
            className="after:absolute after:inset-0 after:rounded-cartao focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:outline-offset-4 focus-visible:after:outline-brasa"
          >
            {produto.nome}
            <SinalNavegacao />
          </Link>
        </h3>
        <p className="mt-auto flex flex-wrap items-baseline gap-x-2 pt-3">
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
      </div>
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
    <ul className={`grid grid-cols-2 gap-3 sm:gap-5 ${quatro ? "md:grid-cols-3 lg:grid-cols-4" : "md:grid-cols-3 xl:grid-cols-4"}`}>
      {produtos.map((p) => (
        <li key={p.id} className="surgir min-w-0">
          <CardProduto produto={p} />
        </li>
      ))}
    </ul>
  );
}
