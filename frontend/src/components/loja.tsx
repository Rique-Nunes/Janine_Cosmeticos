"use client";

import { createContext, use, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { Check, X } from "lucide-react";
import { api } from "@/lib/api";
import type { Carrinho, Usuario } from "@/lib/tipos";

type Loja = {
  /** undefined enquanto carrega; null quando ninguém entrou. */
  usuario: Usuario | null | undefined;
  carrinho: Carrinho | undefined;
  definirUsuario: (usuario: Usuario | null) => void;
  definirCarrinho: (carrinho: Carrinho) => void;
  recarregar: () => Promise<void>;
  avisar: (texto: string, acao?: { rotulo: string; href: string }) => void;
};

const Contexto = createContext<Loja | null>(null);

export function useLoja() {
  const loja = use(Contexto);
  if (!loja) throw new Error("useLoja fora de LojaProvider");
  return loja;
}

const VAZIO: Carrinho = { itens: [], quantidade: 0, subtotal: "0" };

type Aviso = { id: number; texto: string; acao?: { rotulo: string; href: string } };

export function LojaProvider({ children }: { children: React.ReactNode }) {
  const [usuario, definirUsuario] = useState<Usuario | null>();
  const [carrinho, definirCarrinho] = useState<Carrinho>();
  const [aviso, setAviso] = useState<Aviso | null>(null);
  const proximoId = useRef(0);

  const recarregar = useCallback(async () => {
    const [eu, itens] = await Promise.all([
      api<Usuario | null>("/auth/eu").catch(() => null),
      api<Carrinho>("/carrinho").catch(() => VAZIO),
    ]);
    definirUsuario(eu);
    definirCarrinho(itens);
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- só grava depois da resposta da API
    void recarregar();
  }, [recarregar]);

  const avisar = useCallback((texto: string, acao?: Aviso["acao"]) => {
    setAviso({ id: ++proximoId.current, texto, acao });
  }, []);

  useEffect(() => {
    if (!aviso) return;
    const espera = setTimeout(() => setAviso(null), 6000);
    return () => clearTimeout(espera);
  }, [aviso]);

  const valor = useMemo(
    () => ({ usuario, carrinho, definirUsuario, definirCarrinho, recarregar, avisar }),
    [usuario, carrinho, recarregar, avisar],
  );

  return (
    <Contexto value={valor}>
      {children}
      <div
        role="status"
        className="pointer-events-none fixed inset-x-0 bottom-24 z-50 flex justify-center px-4 md:bottom-8"
      >
        {aviso && (
          <div
            key={aviso.id}
            className="pointer-events-auto flex items-center gap-3 rounded-full bg-cacau py-2 pr-2 pl-5 text-sm text-branco shadow-xl"
          >
            <Check aria-hidden className="size-4 shrink-0 text-coral" />
            <span>{aviso.texto}</span>
            {aviso.acao && (
              <Link href={aviso.acao.href} onClick={() => setAviso(null)} className="font-semibold whitespace-nowrap underline underline-offset-4">
                {aviso.acao.rotulo}
              </Link>
            )}
            <button
              type="button"
              onClick={() => setAviso(null)}
              aria-label="Fechar aviso"
              className="grid size-9 shrink-0 place-items-center rounded-full hover:bg-cafe"
            >
              <X aria-hidden className="size-4" />
            </button>
          </div>
        )}
      </div>
    </Contexto>
  );
}
