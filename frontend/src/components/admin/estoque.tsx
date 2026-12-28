"use client";

import { useRef, useState } from "react";
import { X } from "lucide-react";
import { api } from "@/lib/api";
import type { EstoqueLinha, PaginaMovimentacoes, TipoMovimentacao } from "@/lib/tipos";
import { useEnvio } from "@/lib/usar-envio";
import { Campo, Erro } from "../campo";
import { useLoja } from "../loja";
import { EtiquetaEstoque, Estado, ListaMovimentacoes, Miniatura, Paginas, Topo, useAtraso, useDados } from "./comum";

export function Estoque({ buscaInicial, situacaoInicial }: { buscaInicial: string; situacaoInicial: string }) {
  const { avisar } = useLoja();
  const [busca, setBusca] = useState(buscaInicial);
  const [situacao, setSituacao] = useState(situacaoInicial);
  const [pagina, setPagina] = useState(1);
  const [aberta, setAberta] = useState<EstoqueLinha | null>(null);
  const janela = useRef<HTMLDialogElement>(null);
  const termo = useAtraso(busca);

  const saldos = useDados<EstoqueLinha[]>(`/admin/estoque?${new URLSearchParams({ busca: termo, situacao })}`);
  const historico = useDados<PaginaMovimentacoes>(`/admin/estoque/movimentacoes?pagina=${pagina}`);

  function abrir(linha: EstoqueLinha) {
    setAberta(linha);
    janela.current?.showModal();
  }

  async function aoRegistrar() {
    janela.current?.close();
    avisar("Movimentação registrada");
    setPagina(1);
    await Promise.all([saldos.recarregar(), historico.recarregar()]);
  }

  return (
    <>
      <Topo titulo="Estoque" />
      <div className="mb-5 grid gap-3 sm:grid-cols-[1fr_auto]">
        <input type="search" aria-label="Buscar no estoque" placeholder="Buscar produto, variação ou SKU" value={busca} maxLength={100} onChange={(e) => setBusca(e.target.value)} className="entrada" />
        <select aria-label="Situação" value={situacao} onChange={(e) => setSituacao(e.target.value)} className="entrada">
          <option value="todos">Todos os saldos</option>
          <option value="baixo">Estoque baixo</option>
          <option value="esgotado">Esgotados</option>
        </select>
      </div>
      <Estado erro={saldos.erro} carregando={!saldos.dados} />
      {saldos.dados?.length === 0 && <p className="cartao p-8 text-center text-suave">Nada encontrado.</p>}
      {saldos.dados && saldos.dados.length > 0 && (
        <ul className="cartao divide-y divide-linha">
          {saldos.dados.map((l) => (
            <li key={l.variacao_id} className="flex flex-wrap items-center gap-x-4 gap-y-2 p-4">
              <Miniatura imagem={l.imagem} categoria={l.categoria} />
              <div className="min-w-0 flex-1 basis-[calc(100%-5rem)] sm:basis-0">
                <p className="font-semibold">{l.produto}</p>
                <p className="text-sm text-suave">
                  {l.variacao}
                  {l.sku && `, ${l.sku}`}
                </p>
              </div>
              <EtiquetaEstoque estoque={l.estoque} minimo={l.estoque_minimo} />
              <button type="button" onClick={() => abrir(l)} aria-label={`Movimentar ${l.produto}, ${l.variacao}`} className="botao botao-claro ml-auto sm:ml-0">
                Movimentar
              </button>
            </li>
          ))}
        </ul>
      )}

      <section className="cartao mt-8 p-6">
        <h2 className="text-xl">Histórico</h2>
        <Estado erro={historico.erro} carregando={!historico.dados} />
        {historico.dados && (
          <>
            <ListaMovimentacoes itens={historico.dados.itens} />
            <Paginas pagina={historico.dados.pagina} paginas={historico.dados.paginas} aoMudar={setPagina} />
          </>
        )}
      </section>

      <dialog
        ref={janela}
        aria-label="Movimentar estoque"
        onClose={() => setAberta(null)}
        onClick={(e) => e.target === e.currentTarget && e.currentTarget.close()}
        className="m-auto w-[min(28rem,calc(100vw-2rem))] rounded-cartao bg-creme text-cacau"
      >
        {aberta && <Movimentar linha={aberta} aoRegistrar={aoRegistrar} aoFechar={() => janela.current?.close()} />}
      </dialog>
    </>
  );
}

const TIPOS: { valor: TipoMovimentacao; rotulo: string }[] = [
  { valor: "entrada", rotulo: "Entrada" },
  { valor: "saida", rotulo: "Saída" },
  { valor: "ajuste", rotulo: "Ajuste" },
];

function Movimentar({
  linha,
  aoRegistrar,
  aoFechar,
}: {
  linha: EstoqueLinha;
  aoRegistrar: () => Promise<void>;
  aoFechar: () => void;
}) {
  const [tipo, setTipo] = useState<TipoMovimentacao>("entrada");
  const { enviando, erro, campos, enviar } = useEnvio();

  function salvar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    void enviar(async () => {
      await api("/admin/estoque/movimentacoes", {
        metodo: "POST",
        corpo: {
          variacao_id: linha.variacao_id,
          tipo,
          quantidade: Number(f.get("quantidade")),
          observacao: f.get("observacao"),
        },
      });
      await aoRegistrar();
    });
  }

  return (
    <form method="post" onSubmit={salvar} className="space-y-5 p-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-2xl">Movimentar estoque</h2>
          <p className="mt-1 text-suave">
            {linha.produto}, {linha.variacao}. Saldo atual: <strong className="text-cacau">{linha.estoque}</strong>
          </p>
        </div>
        <button type="button" onClick={aoFechar} aria-label="Fechar" className="grid size-11 shrink-0 place-items-center rounded-full hover:bg-areia">
          <X aria-hidden className="size-5" />
        </button>
      </div>
      <fieldset className="grid grid-cols-3 rounded-full border border-linha bg-branco p-1">
        <legend className="sr-only">Tipo</legend>
        {TIPOS.map((t) => (
          <label key={t.valor} className="rounded-full py-2 text-center font-medium has-checked:bg-cacau has-checked:text-branco has-focus-visible:outline-2 has-focus-visible:outline-brasa">
            <input type="radio" name="tipo" className="sr-only" checked={tipo === t.valor} onChange={() => setTipo(t.valor)} />
            {t.rotulo}
          </label>
        ))}
      </fieldset>
      <Campo
        rotulo={tipo === "ajuste" ? "Quantidade contada" : "Unidades"}
        ajuda={tipo === "ajuste" ? "O saldo passa a ser exatamente este número." : undefined}
        name="quantidade"
        type="number"
        min={tipo === "ajuste" ? 0 : 1}
        max={99999}
        required
        autoFocus
        erro={campos.quantidade ?? campos.geral}
      />
      <Campo rotulo="Observação" name="observacao" maxLength={200} placeholder="Ex.: reposição, avaria" erro={campos.observacao} />
      <Erro>{erro}</Erro>
      <button disabled={enviando} className="botao botao-coral w-full">
        {enviando ? "Registrando…" : "Registrar"}
      </button>
    </form>
  );
}
