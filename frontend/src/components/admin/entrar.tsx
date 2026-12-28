"use client";

import { api, ErroApi } from "@/lib/api";
import { irComCargaCompleta } from "@/lib/navegar";
import { useEntrada } from "@/lib/usar-entrada";
import { useEnvio } from "@/lib/usar-envio";
import { Campo, CampoCodigo, Erro } from "../campo";

export function EntrarAdmin() {
  const { enviando, erro, campos, enviar } = useEnvio();
  const { pedeCodigo, entrar } = useEntrada();

  function aoEnviar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const formulario = e.currentTarget;
    void enviar(async () => {
      const usuario = await entrar(formulario);
      if (usuario.papel !== "admin") {
        await api("/auth/logout", { metodo: "POST" });
        throw new ErroApi(403, "Esta conta não tem acesso à administração.");
      }
      // Carga completa: o layout do painel confere a sessão no servidor.
      irComCargaCompleta("/admin");
    });
  }

  return (
    <form method="post" onSubmit={aoEnviar} className="space-y-4">
      <Erro>{campos.codigo ? "" : erro}</Erro>
      <Campo rotulo="E-mail" name="email" type="email" autoComplete="username" required erro={campos.email} />
      <Campo rotulo="Senha" name="senha" type="password" autoComplete="current-password" required erro={campos.senha} />
      {pedeCodigo && (
        <CampoCodigo focar ajuda="Do aplicativo no celular ou um código de recuperação." erro={campos.codigo} />
      )}
      <button disabled={enviando} className="botao botao-escuro w-full">
        {enviando ? "Entrando…" : "Entrar"}
      </button>
    </form>
  );
}
