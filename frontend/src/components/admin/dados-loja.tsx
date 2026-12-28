"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { mascaraCnpj, mascaraTelefone } from "@/lib/formato";
import type { ConfiguracaoLoja } from "@/lib/tipos";
import { useAvisoDeSaida } from "@/lib/usar-aviso-saida";
import { useEnvio } from "@/lib/usar-envio";
import { Campo, CampoTexto, Erro } from "../campo";
import { useLoja } from "../loja";
import { Estado, Topo, useDados } from "./comum";

export function DadosDaLoja() {
  const { dados, erro } = useDados<ConfiguracaoLoja>("/admin/loja");
  return (
    <>
      <Topo titulo="Dados da loja" />
      <p className="mb-5 text-suave">Aparecem no rodapé do site. O que ficar em branco não é mostrado.</p>
      <Estado erro={erro} carregando={!dados} />
      {dados && <Formulario inicial={dados} />}
    </>
  );
}

const PAGINAS = [
  { nome: "privacidade", rotulo: "Política de privacidade", ajuda: "Publique antes de divulgar o site, que já recebe dados de clientes." },
  { nome: "trocas", rotulo: "Trocas e devoluções", ajuda: undefined },
  { nome: "entrega", rotulo: "Entrega", ajuda: undefined },
] as const;

function Formulario({ inicial }: { inicial: ConfiguracaoLoja }) {
  const { avisar } = useLoja();
  const { enviando, erro, campos, enviar } = useEnvio();
  const [whatsapp, setWhatsapp] = useState(mascaraTelefone(inicial.whatsapp ?? ""));
  const [alterado, setAlterado] = useState(false);
  useAvisoDeSaida(alterado);
  const [cnpj, setCnpj] = useState(mascaraCnpj(inicial.cnpj ?? ""));

  function salvar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const corpo = Object.fromEntries(new FormData(e.currentTarget));
    void enviar(async () => {
      await api("/admin/loja", { metodo: "PUT", corpo });
      setAlterado(false);
      avisar("Dados da loja salvos");
    });
  }

  const campo = (nome: keyof ConfiguracaoLoja) => ({ name: nome, defaultValue: inicial[nome], erro: campos[nome] });

  return (
    <form method="post" onSubmit={salvar} onChange={() => setAlterado(true)} className="space-y-6">
      <section className="cartao grid gap-4 p-5 sm:grid-cols-2 md:p-7">
        <h2 className="text-2xl sm:col-span-2">Contato</h2>
        <Campo
          rotulo="WhatsApp"
          name="whatsapp"
          type="tel"
          value={whatsapp}
          onChange={(e) => setWhatsapp(mascaraTelefone(e.target.value))}
          erro={campos.whatsapp}
        />
        <Campo rotulo="E-mail" type="email" maxLength={254} {...campo("email")} />
        <Campo rotulo="Instagram" ajuda="Nome do perfil, como @janinecosmeticos." maxLength={200} {...campo("instagram")} />
        <Campo rotulo="Facebook" ajuda="Nome que aparece no endereço da página." maxLength={200} {...campo("facebook")} />
        <Campo rotulo="Endereço" className="sm:col-span-2" maxLength={250} {...campo("endereco")} />
        <Campo rotulo="Horário de atendimento" className="sm:col-span-2" maxLength={150} {...campo("horario")} />
      </section>
      <section className="cartao grid gap-4 p-5 sm:grid-cols-2 md:p-7">
        <h2 className="text-2xl sm:col-span-2">Empresa</h2>
        <Campo rotulo="Razão social" maxLength={150} {...campo("razao_social")} />
        <Campo rotulo="CNPJ" name="cnpj" value={cnpj} onChange={(e) => setCnpj(mascaraCnpj(e.target.value))} erro={campos.cnpj} />
      </section>
      <section className="cartao space-y-4 p-5 md:p-7">
        <h2 className="text-2xl">Páginas de informação</h2>
        <p className="text-suave">
          Cada texto preenchido vira uma página com link no rodapé. Deixe uma linha em branco entre os parágrafos e comece
          a linha com “# ” para fazer um subtítulo.
        </p>
        {PAGINAS.map((p) => (
          <CampoTexto key={p.nome} rotulo={p.rotulo} ajuda={p.ajuda} rows={8} maxLength={30000} {...campo(p.nome)} />
        ))}
      </section>
      <div className="empty:hidden">{erro && <Erro>{erro}</Erro>}</div>
      <div className="sticky bottom-0 z-10 -mx-4 flex flex-wrap items-center gap-3 border-t border-linha bg-creme px-4 py-3 md:-mx-8 md:px-8">
        <button disabled={enviando} className="botao botao-coral">
          {enviando ? "Salvando…" : "Salvar dados da loja"}
        </button>
      </div>
    </form>
  );
}
