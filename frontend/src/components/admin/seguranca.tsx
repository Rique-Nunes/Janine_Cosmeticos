"use client";

import { useState } from "react";
import { ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import type { ConfiguracaoDoisFatores, DoisFatores } from "@/lib/tipos";
import { useEnvio } from "@/lib/usar-envio";
import { Campo, CampoCodigo, Erro } from "../campo";
import { useLoja } from "../loja";
import { Estado, Etiqueta, useDados } from "./comum";

const CAMINHO = "/admin/dois-fatores";

export function Seguranca() {
  const { avisar } = useLoja();
  const { dados, erro: erroAoLer, recarregar } = useDados<DoisFatores>(CAMINHO);
  const { enviando, erro, campos, enviar } = useEnvio();
  const [configuracao, setConfiguracao] = useState<ConfiguracaoDoisFatores | null>(null);
  const [codigos, setCodigos] = useState<string[] | null>(null);

  const aoEnviar = (acao: (corpo: Record<string, FormDataEntryValue>) => Promise<void>) => (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const corpo = Object.fromEntries(new FormData(e.currentTarget));
    void enviar(() => acao(corpo));
  };

  const iniciar = aoEnviar(async (corpo) => {
    setConfiguracao(await api(`${CAMINHO}/iniciar`, { metodo: "POST", corpo }));
  });
  const ativar = aoEnviar(async (corpo) => {
    const r = await api<{ codigos: string[] }>(`${CAMINHO}/ativar`, { metodo: "POST", corpo });
    setCodigos(r.codigos);
    setConfiguracao(null);
    await recarregar();
  });
  const desativar = aoEnviar(async (corpo) => {
    const r = await api<{ mensagem: string }>(`${CAMINHO}/desativar`, { metodo: "POST", corpo });
    setCodigos(null);
    avisar(r.mensagem);
    await recarregar();
  });

  const aviso = <div className="empty:hidden">{erro && <Erro>{erro}</Erro>}</div>;

  return (
    <section id="seguranca" className="cartao mt-10 space-y-4 p-5 md:p-7">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="text-2xl">Segurança do seu acesso</h2>
        {dados?.ativo && <Etiqueta tom="bom">Ativa</Etiqueta>}
      </div>
      <p className="max-w-prose text-suave">
        Com a verificação em duas etapas, entrar no painel pede também um código do seu celular. Mesmo que alguém descubra
        sua senha, não consegue entrar.
      </p>
      <Estado erro={erroAoLer} carregando={!dados} />

      {codigos && (
        <div className="space-y-3 rounded-2xl bg-areia p-5">
          <h3 className="text-xl">Guarde estes códigos de recuperação</h3>
          <p className="max-w-prose">
            Eles são a entrada se você perder o celular. Cada um vale uma vez, e <strong>não aparecem de novo</strong>.
          </p>
          <ul className="grid max-w-md grid-cols-1 gap-x-6 gap-y-1 font-mono sm:grid-cols-2">
            {codigos.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
          <div className="flex flex-wrap gap-3 pt-1">
            <button
              type="button"
              className="botao botao-claro"
              onClick={() =>
                navigator.clipboard.writeText(codigos.join("\n")).then(
                  () => avisar("Códigos copiados"),
                  () => avisar("Não foi possível copiar. Anote os códigos."),
                )
              }
            >
              Copiar
            </button>
            <button type="button" className="botao botao-escuro" onClick={() => setCodigos(null)}>
              Já guardei
            </button>
          </div>
        </div>
      )}

      {dados && !dados.ativo && !configuracao && (
        <form method="post" onSubmit={iniciar} className="max-w-sm space-y-4">
          {aviso}
          <Campo rotulo="Sua senha" name="senha" type="password" autoComplete="current-password" required erro={campos.senha} />
          <button disabled={enviando} className="botao botao-escuro">
            <ShieldCheck aria-hidden className="size-5" /> Ativar verificação
          </button>
        </form>
      )}

      {configuracao && (
        <form method="post" onSubmit={ativar} className="space-y-4">
          <ol className="max-w-prose list-decimal space-y-2 pl-5">
            <li>Instale um aplicativo autenticador no celular, como Google Authenticator ou Microsoft Authenticator.</li>
            <li>No aplicativo, escolha adicionar conta e aponte a câmera para a imagem abaixo.</li>
            <li>Digite aqui o código de 6 números que aparecer.</li>
          </ol>
          {/* eslint-disable-next-line @next/next/no-img-element -- imagem gerada na hora, em data: */}
          <img src={configuracao.qr} alt="Código QR para o aplicativo autenticador" className="size-52 rounded-xl bg-branco" />
          <p className="text-sm text-suave">
            Não consegue usar a câmera? Digite esta chave no aplicativo:{" "}
            <span className="font-mono text-cacau wrap-anywhere">{configuracao.chave.match(/.{1,4}/g)?.join(" ")}</span>
          </p>
          <div className="max-w-sm space-y-4">
            {aviso}
            <CampoCodigo ajuda="6 números. Muda a cada 30 segundos." erro={campos.codigo} />
            <div className="flex flex-wrap gap-3">
              <button disabled={enviando} className="botao botao-escuro">
                {enviando ? "Conferindo…" : "Confirmar"}
              </button>
              <button type="button" className="botao botao-claro" onClick={() => setConfiguracao(null)}>
                Cancelar
              </button>
            </div>
          </div>
        </form>
      )}

      {dados?.ativo && !codigos && (
        <details className="max-w-sm">
          <summary className="cursor-pointer py-2 font-medium">Desativar verificação</summary>
          <form method="post" onSubmit={desativar} className="mt-3 space-y-4">
            {aviso}
            <Campo rotulo="Sua senha" name="senha" type="password" autoComplete="current-password" required erro={campos.senha} />
            <CampoCodigo ajuda="Do aplicativo ou um código de recuperação." erro={campos.codigo} />
            <button disabled={enviando} className="botao botao-claro">
              Desativar
            </button>
          </form>
          <p className="mt-3 text-sm text-suave">Códigos de recuperação restantes: {dados.codigos_restantes}.</p>
        </details>
      )}
    </section>
  );
}
