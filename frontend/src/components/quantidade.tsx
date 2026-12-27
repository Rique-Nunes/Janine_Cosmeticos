"use client";

import { Minus, Plus } from "lucide-react";

export function Quantidade({
  valor,
  maximo,
  aoMudar,
  desativado = false,
  rotulo = "Quantidade",
}: {
  valor: number;
  maximo: number;
  aoMudar: (n: number) => void;
  desativado?: boolean;
  rotulo?: string;
}) {
  const botao = "grid size-11 place-items-center rounded-full hover:bg-areia disabled:opacity-35";
  return (
    <div role="group" aria-label={rotulo} className="inline-flex items-center rounded-full border border-linha bg-branco">
      <button
        type="button"
        aria-label="Diminuir quantidade"
        disabled={desativado || valor <= 1}
        onClick={() => aoMudar(Math.min(valor - 1, Math.max(1, maximo)))}
        className={botao}
      >
        <Minus aria-hidden className="size-4" />
      </button>
      <output className="min-w-7 text-center font-semibold tabular-nums">{valor}</output>
      <button
        type="button"
        aria-label="Aumentar quantidade"
        disabled={desativado || valor >= maximo}
        onClick={() => aoMudar(valor + 1)}
        className={botao}
      >
        <Plus aria-hidden className="size-4" />
      </button>
    </div>
  );
}
