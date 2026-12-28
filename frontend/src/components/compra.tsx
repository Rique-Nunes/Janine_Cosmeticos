"use client";

import { useEffect, useState } from "react";
import { Check, ShoppingBag } from "lucide-react";
import { api, mensagemDe } from "@/lib/api";
import { reais } from "@/lib/formato";
import type { Carrinho, Variacao } from "@/lib/tipos";
import { useLoja } from "./loja";
import { Quantidade } from "./quantidade";

export function Compra({ variacoes }: { variacoes: Variacao[] }) {
  const { definirCarrinho, avisar } = useLoja();
  const [escolhida, setEscolhida] = useState(() => variacoes.find((v) => v.estoque > 0) ?? variacoes[0]);
  const [quantidade, setQuantidade] = useState(1);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");
  const [adicionado, setAdicionado] = useState(false);

  useEffect(() => {
    if (!adicionado) return;
    const espera = setTimeout(() => setAdicionado(false), 2000);
    return () => clearTimeout(espera);
  }, [adicionado]);

  const esgotado = escolhida.estoque === 0;
  const unica = variacoes.length === 1;

  function escolher(v: Variacao) {
    setEscolhida(v);
    setQuantidade((q) => Math.min(q, Math.max(1, v.estoque)));
    setErro("");
  }

  async function adicionar(e: React.FormEvent) {
    e.preventDefault();
    setEnviando(true);
    setErro("");
    try {
      definirCarrinho(
        await api<Carrinho>("/carrinho/itens", {
          metodo: "POST",
          corpo: { variacao_id: escolhida.id, quantidade },
        }),
      );
      setQuantidade(1);
      setAdicionado(true);
      avisar("Adicionado ao carrinho", { rotulo: "Ver carrinho", href: "/carrinho" });
    } catch (e) {
      setErro(mensagemDe(e));
    } finally {
      setEnviando(false);
    }
  }

  // O <form> também isola os rádios: o streaming do Next pode manter uma cópia oculta
  // da página no DOM, e o React não aceita rádios de mesmo nome fora do seu controle.
  return (
    <form method="post" onSubmit={adicionar} className="mt-5">
      <p aria-live="polite" className="flex flex-wrap items-baseline gap-x-3">
        <span className="font-titulo text-3xl font-semibold">{reais(escolhida.preco)}</span>
        {escolhida.preco_original && (
          <s className="text-lg text-suave">
            <span className="sr-only">Preço anterior: </span>
            {reais(escolhida.preco_original)}
          </s>
        )}
      </p>

      {!(unica && /^[uú]nic[oa]$/i.test(escolhida.nome)) && (
        <fieldset className="mt-6">
          <legend className="mb-2.5">
            Opção: <strong className="font-semibold">{escolhida.nome}</strong>
          </legend>
          <div className="flex flex-wrap gap-2.5">
            {variacoes.map((v) => (
              <label
                key={v.id}
                className="flex min-h-11 items-center gap-2 rounded-full border border-linha bg-branco px-4 py-2 transition-colors hover:border-cafe has-checked:border-cacau has-checked:ring-1 has-checked:ring-cacau has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-brasa"
              >
                <input
                  type="radio"
                  name="variacao"
                  className="sr-only"
                  checked={v.id === escolhida.id}
                  onChange={() => escolher(v)}
                />
                {v.cor_hex && (
                  <span
                    aria-hidden
                    className="size-5 rounded-full border border-cacau/15"
                    style={{ background: v.cor_hex }}
                  />
                )}
                <span className={v.estoque === 0 ? "text-suave line-through" : ""}>{v.nome}</span>
                {v.estoque === 0 && <span className="sr-only">(esgotado)</span>}
              </label>
            ))}
          </div>
        </fieldset>
      )}

      <p className="mt-5 min-h-6 text-[0.9375rem]">
        {esgotado ? (
          <span className="text-suave">Esgotado no momento.</span>
        ) : escolhida.estoque <= 3 ? (
          <span className="font-medium text-brasa">
            {escolhida.estoque === 1 ? "Última unidade em estoque" : `Últimas ${escolhida.estoque} unidades em estoque`}
          </span>
        ) : (
          <span className="font-medium text-folha">Em estoque</span>
        )}
      </p>

      {/* No celular a ação fica presa ao rodapé da tela. */}
      <div
        data-barra-compra
        className="fixed inset-x-0 bottom-0 z-30 flex items-center gap-3 border-t border-linha bg-creme p-3 md:static md:mt-3 md:border-0 md:p-0"
      >
        <Quantidade
          valor={quantidade}
          maximo={Math.min(99, escolhida.estoque)}
          aoMudar={setQuantidade}
          desativado={esgotado}
        />
        <button
          type="submit"
          disabled={esgotado || enviando}
          className="botao botao-coral flex-1 px-3 whitespace-nowrap md:min-h-13"
        >
          {adicionado ? (
            <Check aria-hidden className="pular size-5" />
          ) : (
            <ShoppingBag aria-hidden className="hidden size-5 lg:block" />
          )}
          {esgotado ? "Esgotado" : enviando ? "Adicionando…" : adicionado ? "Adicionado" : "Adicionar ao carrinho"}
        </button>
      </div>
      <p role="alert" className="mt-3 font-medium text-brasa empty:hidden">
        {erro}
      </p>
    </form>
  );
}
