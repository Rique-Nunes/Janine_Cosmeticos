"use client";

import { useState } from "react";
import { Plus } from "lucide-react";
import { api, mensagemDe } from "@/lib/api";
import { plural } from "@/lib/formato";
import type { CategoriaAdmin } from "@/lib/tipos";
import { useEnvio } from "@/lib/usar-envio";
import { Campo, Erro } from "../campo";
import { useLoja } from "../loja";
import { Etiqueta, Estado, Topo, useDados } from "./comum";

export function Categorias() {
  const { dados, erro, recarregar } = useDados<CategoriaAdmin[]>("/admin/categorias");
  const { avisar } = useLoja();
  const [editando, setEditando] = useState<number | "nova" | null>(null);
  const [erroExcluir, setErroExcluir] = useState("");

  async function aoSalvar() {
    setEditando(null);
    avisar("Categoria salva");
    await recarregar();
  }

  async function excluir(c: CategoriaAdmin) {
    if (!window.confirm(`Excluir a categoria “${c.nome}”?`)) return;
    try {
      await api(`/admin/categorias/${c.id}`, { metodo: "DELETE" });
      setErroExcluir("");
      await recarregar();
    } catch (e) {
      setErroExcluir(mensagemDe(e));
    }
  }

  return (
    <>
      <Topo titulo="Categorias">
        <button type="button" onClick={() => setEditando("nova")} className="botao botao-coral">
          <Plus aria-hidden className="size-4" /> Nova categoria
        </button>
      </Topo>
      <p className="mb-5 text-suave">Elas formam o menu da loja, na ordem definida aqui. Categorias sem produto não aparecem.</p>
      <div className="mb-4 empty:hidden">{erroExcluir && <Erro>{erroExcluir}</Erro>}</div>
      <Estado erro={erro} carregando={!dados} />
      {editando === "nova" && (
        <div className="cartao mb-5 p-5">
          <Formulario ordem={dados?.length ?? 0} aoSalvar={aoSalvar} aoCancelar={() => setEditando(null)} />
        </div>
      )}
      {dados && dados.length > 0 && (
        <ul className="cartao divide-y divide-linha">
          {dados.map((c) => (
            <li key={c.id} className="p-5">
              {editando === c.id ? (
                <Formulario categoria={c} ordem={c.ordem} aoSalvar={aoSalvar} aoCancelar={() => setEditando(null)} />
              ) : (
                <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
                  <div className="min-w-48 flex-1">
                    <p className="font-semibold">{c.nome}</p>
                    <p className="text-sm text-suave">
                      {plural(c.total_produtos ?? 0, "produto", "produtos")}
                      {c.descricao && `. ${c.descricao}`}
                    </p>
                  </div>
                  {!c.ativa && <Etiqueta tom="neutro">Inativa</Etiqueta>}
                  <button type="button" onClick={() => setEditando(c.id)} className="link min-h-11" aria-label={`Editar ${c.nome}`}>
                    Editar
                  </button>
                  <button type="button" onClick={() => excluir(c)} className="min-h-11 font-medium text-brasa hover:underline" aria-label={`Excluir ${c.nome}`}>
                    Excluir
                  </button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      {dados?.length === 0 && editando !== "nova" && (
        <p className="cartao p-8 text-center text-suave">Nenhuma categoria ainda.</p>
      )}
    </>
  );
}

function Formulario({
  categoria,
  ordem,
  aoSalvar,
  aoCancelar,
}: {
  categoria?: CategoriaAdmin;
  ordem: number;
  aoSalvar: () => Promise<void>;
  aoCancelar: () => void;
}) {
  const { enviando, erro, campos, enviar } = useEnvio();

  function salvar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    void enviar(async () => {
      await api(`/admin/categorias${categoria ? `/${categoria.id}` : ""}`, {
        metodo: categoria ? "PUT" : "POST",
        corpo: {
          nome: f.get("nome"),
          descricao: f.get("descricao"),
          ordem: Number(f.get("ordem")),
          ativa: f.has("ativa"),
        },
      });
      await aoSalvar();
    });
  }

  return (
    <form method="post" onSubmit={salvar} className="grid gap-4 sm:grid-cols-[1fr_8rem]">
      <div className="empty:hidden sm:col-span-2">{erro && <Erro>{erro}</Erro>}</div>
      <Campo rotulo="Nome" name="nome" defaultValue={categoria?.nome} required minLength={2} maxLength={60} autoFocus erro={campos.nome} />
      <Campo rotulo="Ordem" name="ordem" type="number" min={0} max={999} defaultValue={ordem} required erro={campos.ordem} />
      <Campo rotulo="Descrição" name="descricao" defaultValue={categoria?.descricao} maxLength={200} erro={campos.descricao} className="sm:col-span-2" />
      <label className="flex min-h-11 items-center gap-3 sm:col-span-2">
        <input type="checkbox" name="ativa" defaultChecked={categoria?.ativa ?? true} className="size-5 accent-cacau" />
        Visível na loja, com seus produtos
      </label>
      <div className="flex gap-3 sm:col-span-2">
        <button disabled={enviando} className="botao botao-escuro">
          {enviando ? "Salvando…" : "Salvar"}
        </button>
        <button type="button" onClick={aoCancelar} className="botao botao-claro">
          Cancelar
        </button>
      </div>
    </form>
  );
}
