"use client";

import Link from "next/link";
import { useState } from "react";
import { Plus } from "lucide-react";
import { reais } from "@/lib/formato";
import type { CategoriaAdmin, PaginaProdutosAdmin } from "@/lib/tipos";
import { Etiqueta, Estado, Miniatura, Paginas, Topo, useAtraso, useDados } from "./comum";

export function ListaProdutos() {
  const [busca, setBusca] = useState("");
  const [categoria, setCategoria] = useState("");
  const [situacao, setSituacao] = useState("todos");
  const [pagina, setPagina] = useState(1);
  const termo = useAtraso(busca);

  const parametros = new URLSearchParams({ busca: termo, situacao, pagina: String(pagina) });
  if (categoria) parametros.set("categoria_id", categoria);
  const { dados, erro } = useDados<PaginaProdutosAdmin>(`/admin/produtos?${parametros}`);
  const { dados: categorias } = useDados<CategoriaAdmin[]>("/admin/categorias");

  const filtrar = (mudar: (v: string) => void) => (e: { target: { value: string } }) => {
    mudar(e.target.value);
    setPagina(1);
  };

  return (
    <>
      <Topo titulo="Produtos">
        <Link href="/admin/produtos/novo" className="botao botao-coral">
          <Plus aria-hidden className="size-4" /> Novo produto
        </Link>
      </Topo>
      <div className="mb-5 grid gap-3 sm:grid-cols-[1fr_auto_auto]">
        <input
          type="search"
          aria-label="Buscar produto"
          placeholder="Buscar por nome ou marca"
          value={busca}
          maxLength={100}
          onChange={filtrar(setBusca)}
          className="entrada"
        />
        <select aria-label="Categoria" value={categoria} onChange={filtrar(setCategoria)} className="entrada">
          <option value="">Todas as categorias</option>
          {categorias?.map((c) => (
            <option key={c.id} value={c.id}>
              {c.nome}
            </option>
          ))}
        </select>
        <select aria-label="Situação" value={situacao} onChange={filtrar(setSituacao)} className="entrada">
          <option value="todos">Ativos e inativos</option>
          <option value="ativos">Só ativos</option>
          <option value="inativos">Só inativos</option>
        </select>
      </div>
      <Estado erro={erro} carregando={!dados} />
      {dados && dados.total === 0 && (
        <p className="cartao p-8 text-center text-suave">
          {termo || categoria || situacao !== "todos"
            ? "Nenhum produto com esses filtros."
            : "Nenhum produto cadastrado. Comece pelo botão Novo produto."}
        </p>
      )}
      {dados && dados.total > 0 && (
        <>
          <ul className="cartao divide-y divide-linha">
            {dados.itens.map((p) => (
              <li key={p.id} className="relative flex items-center gap-4 p-4 hover:bg-creme">
                <Miniatura imagem={p.imagem} nome={`${p.categoria} ${p.nome}`} />
                <div className="min-w-0 flex-1">
                  <Link
                    href={`/admin/produtos/${p.id}`}
                    className="font-semibold after:absolute after:inset-0"
                  >
                    {p.nome}
                  </Link>
                  <p className="text-sm text-suave">
                    {p.marca}, {p.categoria}
                  </p>
                </div>
                <div className="flex flex-col items-end gap-1.5 md:flex-row md:items-center md:gap-6">
                  <p className="text-right">
                    <span className="font-semibold">{reais(p.preco_promocional ?? p.preco)}</span>
                    {p.preco_promocional && <s className="block text-sm text-suave">{reais(p.preco)}</s>}
                  </p>
                  {!p.ativo ? (
                    <Etiqueta tom="neutro">Inativo</Etiqueta>
                  ) : p.estoque === 0 ? (
                    <Etiqueta tom="ruim">Esgotado</Etiqueta>
                  ) : (
                    <Etiqueta tom="bom">{p.estoque} un.</Etiqueta>
                  )}
                </div>
              </li>
            ))}
          </ul>
          <Paginas pagina={dados.pagina} paginas={dados.paginas} aoMudar={setPagina} />
        </>
      )}
    </>
  );
}
