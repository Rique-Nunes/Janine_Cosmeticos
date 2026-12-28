"use client";

import Image from "next/image";
import { useCallback, useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { api, ErroApi, mensagemDe } from "@/lib/api";
import { irComCargaCompleta } from "@/lib/navegar";
import { dataHora } from "@/lib/formato";
import type { Movimentacao } from "@/lib/tipos";
import { ArteProduto } from "../arte-produto";
import { Erro } from "../campo";

/** Busca dados do painel e refaz a leitura quando o caminho muda ou ao chamar recarregar. */
export function useDados<T>(caminho: string) {
  const [dados, setDados] = useState<T>();
  const [erro, setErro] = useState("");
  const pedido = useRef(0);

  const recarregar = useCallback(async () => {
    const atual = ++pedido.current;
    try {
      const resposta = await api<T>(caminho);
      // Descarta respostas antigas que chegam fora de ordem.
      if (atual !== pedido.current) return;
      setDados(resposta);
      setErro("");
    } catch (e) {
      if (atual !== pedido.current) return;
      if (e instanceof ErroApi && (e.status === 401 || e.status === 403)) {
        irComCargaCompleta("/admin/entrar");
        return;
      }
      setErro(mensagemDe(e));
    }
  }, [caminho]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- só grava depois da resposta da API
    void recarregar();
  }, [recarregar]);

  return { dados, erro, recarregar };
}

/** Valor que só muda depois de uma pausa na digitação. */
export function useAtraso(valor: string, ms = 300) {
  const [atrasado, setAtrasado] = useState(valor);
  useEffect(() => {
    const espera = setTimeout(() => setAtrasado(valor), ms);
    return () => clearTimeout(espera);
  }, [valor, ms]);
  return atrasado;
}

export function Topo({ titulo, children }: { titulo: string; children?: React.ReactNode }) {
  return (
    <div className="mb-7 flex flex-wrap items-center justify-between gap-4">
      <h1 className="text-3xl md:text-4xl">{titulo}</h1>
      {children}
    </div>
  );
}

export function Estado({ erro, carregando }: { erro: string; carregando: boolean }) {
  if (erro) return <Erro>{erro}</Erro>;
  if (carregando) {
    return (
      <p role="status" className="py-8 text-suave">
        Carregando…
      </p>
    );
  }
  return null;
}

export function Miniatura({ imagem, categoria }: { imagem: string | null; categoria: string }) {
  return (
    <span className="relative block size-12 shrink-0 overflow-hidden rounded-lg bg-areia">
      {imagem ? (
        <Image src={imagem} alt="" fill sizes="48px" className="object-cover" />
      ) : (
        <ArteProduto categoria={categoria} className="size-full" />
      )}
    </span>
  );
}

const TONS = {
  bom: "bg-[#e2ebe2] text-[#2f4d36]",
  alerta: "bg-[#fbe9c8] text-[#6b4708]",
  ruim: "bg-[#f8e3dd] text-[#7d2e1f]",
  neutro: "bg-areia text-cacau",
};

export function Etiqueta({ tom, children }: { tom: keyof typeof TONS; children: React.ReactNode }) {
  return (
    <span className={`inline-block rounded-full px-2.5 py-1 text-sm font-medium whitespace-nowrap ${TONS[tom]}`}>
      {children}
    </span>
  );
}

export function EtiquetaEstoque({ estoque, minimo }: { estoque: number; minimo: number }) {
  if (estoque === 0) return <Etiqueta tom="ruim">Esgotado</Etiqueta>;
  if (estoque <= minimo) return <Etiqueta tom="alerta">Baixo: {estoque}</Etiqueta>;
  return <Etiqueta tom="bom">{estoque} un.</Etiqueta>;
}

export function Paginas({
  pagina,
  paginas,
  aoMudar,
}: {
  pagina: number;
  paginas: number;
  aoMudar: (n: number) => void;
}) {
  if (paginas <= 1) return null;
  const botao = "grid size-11 place-items-center rounded-full border border-linha bg-branco disabled:opacity-40";
  return (
    <nav aria-label="Páginas" className="mt-6 flex items-center justify-center gap-4">
      <button type="button" aria-label="Página anterior" disabled={pagina <= 1} onClick={() => aoMudar(pagina - 1)} className={botao}>
        <ChevronLeft aria-hidden className="size-5" />
      </button>
      Página {pagina} de {paginas}
      <button type="button" aria-label="Próxima página" disabled={pagina >= paginas} onClick={() => aoMudar(pagina + 1)} className={botao}>
        <ChevronRight aria-hidden className="size-5" />
      </button>
    </nav>
  );
}

const TIPOS = { entrada: "Entrada", saida: "Saída", ajuste: "Ajuste" };

export function ListaMovimentacoes({ itens }: { itens: Movimentacao[] }) {
  if (itens.length === 0) return <p className="py-4 text-suave">Nenhuma movimentação ainda.</p>;
  return (
    <ul className="divide-y divide-linha">
      {itens.map((m) => (
        <li key={m.id} className="flex items-start justify-between gap-4 py-3">
          <div className="min-w-0">
            <p className="font-medium">
              {m.produto} <span className="font-normal text-suave">{m.variacao}</span>
            </p>
            <p className="text-sm text-suave">
              {TIPOS[m.tipo]}, {dataHora(m.criado_em)}
              {m.responsavel && `, ${m.responsavel}`}
              {m.observacao && `. ${m.observacao}`}
            </p>
          </div>
          <p className="shrink-0 text-right tabular-nums">
            <strong className={m.quantidade < 0 ? "text-brasa" : "text-folha"}>
              {m.quantidade > 0 ? "+" : m.quantidade < 0 ? "−" : ""}
              {Math.abs(m.quantidade)}
            </strong>
            <span className="block text-sm text-suave">saldo {m.saldo}</span>
          </p>
        </li>
      ))}
    </ul>
  );
}
