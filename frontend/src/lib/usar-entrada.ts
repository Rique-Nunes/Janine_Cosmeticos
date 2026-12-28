"use client";

import { useState } from "react";
import { api, ErroApi } from "./api";
import type { Usuario } from "./tipos";

/** Login. Contas com verificação em duas etapas recebem um segundo campo, o do código. */
export function useEntrada() {
  const [pedeCodigo, setPedeCodigo] = useState(false);

  async function entrar(formulario: HTMLFormElement) {
    const corpo = Object.fromEntries(new FormData(formulario));
    try {
      return await api<Usuario>("/auth/login", { metodo: "POST", corpo });
    } catch (e) {
      if (e instanceof ErroApi && e.campos.codigo) setPedeCodigo(true);
      throw e;
    }
  }
  return { pedeCodigo, entrar };
}
