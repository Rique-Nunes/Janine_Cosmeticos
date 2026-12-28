"use client";

import Image from "next/image";
import Link from "next/link";
import { useState } from "react";
import { Trash2 } from "lucide-react";
import { api, mensagemDe } from "@/lib/api";
import { plural, reais } from "@/lib/formato";
import type { Carrinho, CarrinhoItem } from "@/lib/tipos";
import { ArteProduto } from "./arte-produto";
import { useLoja } from "./loja";
import { Quantidade } from "./quantidade";

export function PaginaCarrinho() {
  const { carrinho, usuario } = useLoja();

  if (!carrinho) {
    return (
      <div className="largura pt-14" aria-busy>
        <p role="status" className="text-suave">
          Carregando seu carrinho…
        </p>
      </div>
    );
  }
  if (carrinho.itens.length === 0) {
    return (
      <div className="largura pt-16 text-center md:pt-24">
        <h1 className="text-4xl">Seu carrinho está vazio</h1>
        <p className="mt-3 text-lg text-suave">Que tal começar pelos destaques da loja?</p>
        <Link href="/produtos" className="botao botao-coral mt-8">
          Ver produtos
        </Link>
      </div>
    );
  }
  return (
    <div className="largura pt-10 md:pt-14">
      <h1 className="text-4xl md:text-5xl">Carrinho</h1>
      <div className="mt-8 grid items-start gap-8 lg:grid-cols-[1fr_22rem] lg:gap-12">
        <ul className="divide-y divide-linha border-y border-linha">
          {carrinho.itens.map((item) => (
            <Item key={item.id} item={item} />
          ))}
        </ul>
        <section aria-label="Resumo" className="rounded-cartao bg-areia p-6 lg:sticky lg:top-40">
          <h2 className="text-2xl">Resumo</h2>
          <p className="mt-5 flex justify-between">
            <span>{plural(carrinho.quantidade, "item", "itens")}</span>
            <strong className="text-xl">{reais(carrinho.subtotal)}</strong>
          </p>
          <button type="button" disabled className="botao botao-escuro mt-6 w-full">
            Finalizar compra (em breve)
          </button>
          <p className="mt-4 text-[0.9375rem] text-suave">
            A compra pelo site ainda está sendo preparada.{" "}
            {usuario === null ? (
              <>
                <Link href="/entrar?proximo=/carrinho" className="link text-cacau">
                  Entre na sua conta
                </Link>{" "}
                para guardar estes itens.
              </>
            ) : (
              "Seus itens ficam guardados na sua conta."
            )}
          </p>
        </section>
      </div>
    </div>
  );
}

function Item({ item }: { item: CarrinhoItem }) {
  const { definirCarrinho, avisar } = useLoja();
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState("");
  const indisponivel = item.problema === "indisponivel";

  async function desfazer() {
    try {
      definirCarrinho(
        await api<Carrinho>("/carrinho/itens", {
          metodo: "POST",
          corpo: { variacao_id: item.variacao_id, quantidade: Math.min(item.quantidade, item.estoque) },
        }),
      );
    } catch (e) {
      avisar(mensagemDe(e));
    }
  }

  async function executar(metodo: "PATCH" | "DELETE", corpo?: { quantidade: number }) {
    setOcupado(true);
    setErro("");
    try {
      definirCarrinho(await api<Carrinho>(`/carrinho/itens/${item.id}`, { metodo, corpo }));
      if (metodo === "DELETE") {
        avisar(
          `${item.produto} saiu do carrinho`,
          indisponivel ? undefined : { rotulo: "Desfazer", aoClicar: () => void desfazer() },
        );
      }
    } catch (e) {
      setErro(mensagemDe(e));
    } finally {
      setOcupado(false);
    }
  }

  return (
    <li className={`subir grid grid-cols-[5.500rem_1fr] gap-4 py-5 transition-opacity ${ocupado ? "opacity-60" : ""} sm:grid-cols-[7rem_1fr] sm:gap-6`}>
      <div className="relative aspect-square overflow-hidden rounded-xl bg-areia">
        {item.imagem ? (
          <Image src={item.imagem} alt="" fill sizes="112px" className="object-cover" />
        ) : (
          <ArteProduto categoria={item.categoria} className="size-full" />
        )}
      </div>
      <div className={indisponivel ? "text-suave" : ""}>
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="font-sans text-base font-semibold tracking-normal">
              {indisponivel ? (
                item.produto
              ) : (
                <Link href={`/produto/${item.slug}`} className="hover:underline">
                  {item.produto}
                </Link>
              )}
            </h2>
            <p className="mt-0.5 text-[0.9375rem] text-suave">
              {item.marca}, {item.variacao}
            </p>
          </div>
          <p className="font-semibold whitespace-nowrap">{reais(item.subtotal)}</p>
        </div>
        <div className="mt-3 flex items-center justify-between gap-3">
          {indisponivel ? (
            <p className="font-medium text-brasa">Indisponível. Não entra no total.</p>
          ) : (
            <Quantidade
              valor={item.quantidade}
              maximo={Math.min(99, item.estoque)}
              aoMudar={(quantidade) => executar("PATCH", { quantidade })}
              desativado={ocupado}
              rotulo={`Quantidade de ${item.produto}`}
            />
          )}
          <button
            type="button"
            onClick={() => executar("DELETE")}
            disabled={ocupado}
            aria-label={`Remover ${item.produto}`}
            className="grid size-11 place-items-center rounded-full text-suave hover:bg-areia hover:text-cacau"
          >
            <Trash2 aria-hidden className="size-5" />
          </button>
        </div>
        {item.problema === "estoque_insuficiente" && (
          <p className="mt-2 text-[0.9375rem] font-medium text-brasa">
            Só temos {item.estoque} em estoque. Diminua a quantidade.
          </p>
        )}
        <p role="alert" className="mt-2 text-[0.9375rem] font-medium text-brasa empty:hidden">
          {erro}
        </p>
      </div>
    </li>
  );
}
