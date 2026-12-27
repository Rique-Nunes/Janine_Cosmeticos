"use client";

import { useState } from "react";
import { ErroApi, mensagemDe } from "./api";

/** Estado de um formulário: envio em andamento, erro geral e erros por campo. */
export function useEnvio() {
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");
  const [campos, setCampos] = useState<Record<string, string>>({});

  async function enviar(acao: () => Promise<void>) {
    setEnviando(true);
    setErro("");
    setCampos({});
    try {
      await acao();
      return true;
    } catch (e) {
      const porCampo = e instanceof ErroApi ? e.campos : {};
      setCampos(porCampo);
      setErro(Object.keys(porCampo).length ? "Confira os campos destacados." : mensagemDe(e));
      return false;
    } finally {
      setEnviando(false);
    }
  }
  return { enviando, erro, campos, enviar };
}
