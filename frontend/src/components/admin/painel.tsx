"use client";

import Link from "next/link";
import { Plus } from "lucide-react";
import type { Dashboard } from "@/lib/tipos";
import { EtiquetaEstoque, Estado, ListaMovimentacoes, Miniatura, Topo, useDados } from "./comum";

export function Painel() {
  const { dados, erro } = useDados<Dashboard>("/admin/dashboard");
  return (
    <>
      <Topo titulo="Início">
        <Link href="/admin/produtos/novo" className="botao botao-coral">
          <Plus aria-hidden className="size-4" /> Novo produto
        </Link>
      </Topo>
      <Estado erro={erro} carregando={!dados} />
      {dados && (
        <>
          <dl className="grid grid-cols-2 gap-x-6 gap-y-5 rounded-cartao bg-areia p-6 md:grid-cols-5">
            <Numero rotulo="Produtos na loja" valor={dados.produtos_ativos} />
            <Numero rotulo="Unidades" valor={dados.unidades} />
            <Numero rotulo="Estoque baixo" valor={dados.estoque_baixo} href="/admin/estoque?situacao=baixo" />
            <Numero rotulo="Esgotados" valor={dados.esgotados} href="/admin/estoque?situacao=esgotado" />
            <Numero rotulo="Clientes" valor={dados.clientes} />
          </dl>
          <div className="mt-7 grid items-start gap-6 lg:grid-cols-2">
            <section className="cartao p-6">
              <h2 className="text-xl">Precisa repor</h2>
              {dados.alertas.length === 0 ? (
                <p className="py-4 text-suave">Tudo com estoque em dia.</p>
              ) : (
                <ul className="mt-2 divide-y divide-linha">
                  {dados.alertas.map((a) => (
                    <li key={a.variacao_id} className="flex items-center gap-3 py-3">
                      <Miniatura imagem={a.imagem} categoria={a.categoria} />
                      <p className="min-w-0 flex-1">
                        <Link href={`/admin/produtos/${a.produto_id}`} className="font-medium hover:underline">
                          {a.produto}
                        </Link>
                        <span className="block text-sm text-suave">{a.variacao}</span>
                      </p>
                      <EtiquetaEstoque estoque={a.estoque} minimo={a.estoque_minimo} />
                    </li>
                  ))}
                </ul>
              )}
            </section>
            <section className="cartao p-6">
              <h2 className="text-xl">Últimas movimentações</h2>
              <ListaMovimentacoes itens={dados.movimentacoes} />
            </section>
          </div>
        </>
      )}
    </>
  );
}

function Numero({ rotulo, valor, href }: { rotulo: string; valor: number; href?: string }) {
  return (
    <div>
      <dt className="text-[0.9375rem] text-suave">
        {href ? (
          <Link href={href} className="underline decoration-linha underline-offset-4 hover:decoration-cacau">
            {rotulo}
          </Link>
        ) : (
          rotulo
        )}
      </dt>
      <dd className="font-titulo text-3xl font-semibold tabular-nums">{valor}</dd>
    </div>
  );
}
