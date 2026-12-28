"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { ArrowLeft, ArrowRight, ImagePlus, Plus, Trash2, X } from "lucide-react";
import { api, mensagemDe } from "@/lib/api";
import { escreverPreco, lerPreco, reais } from "@/lib/formato";
import type { CategoriaAdmin, Imagem, ProdutoAdmin } from "@/lib/tipos";
import { useAvisoDeSaida } from "@/lib/usar-aviso-saida";
import { useEnvio } from "@/lib/usar-envio";
import { Campo, CampoTexto, Erro, Selecao } from "../campo";
import { useLoja } from "../loja";
import { Estado, Topo, useDados } from "./comum";

type LinhaVariacao = {
  chave: number;
  id?: number;
  nome: string;
  cor_hex: string;
  sku: string;
  preco_adicional: string;
  estoque_minimo: string;
  estoque_inicial: string;
  estoque: number;
  ativa: boolean;
};

const novaVariacao = (chave: number, nome = ""): LinhaVariacao => ({
  chave,
  nome,
  cor_hex: "",
  sku: "",
  preco_adicional: "0",
  estoque_minimo: "3",
  estoque_inicial: "0",
  estoque: 0,
  ativa: true,
});

export function EditorProduto({ id }: { id?: number }) {
  const { dados: categorias, erro: erroCategorias } = useDados<CategoriaAdmin[]>("/admin/categorias");
  return (
    <>
      <Link href="/admin/produtos" className="mb-3 inline-flex items-center gap-1.5 py-1 text-suave hover:underline">
        <ArrowLeft aria-hidden className="size-4" /> Produtos
      </Link>
      <Estado erro={erroCategorias} carregando={!categorias} />
      {categorias?.length === 0 && (
        <p className="cartao p-8">
          Antes do primeiro produto,{" "}
          <Link href="/admin/categorias" className="link">
            crie uma categoria
          </Link>
          .
        </p>
      )}
      {categorias && categorias.length > 0 && (id ? <Carregar id={id} categorias={categorias} /> : <Formulario categorias={categorias} />)}
    </>
  );
}

function Carregar({ id, categorias }: { id: number; categorias: CategoriaAdmin[] }) {
  const { dados, erro } = useDados<ProdutoAdmin>(`/admin/produtos/${id}`);
  if (!dados) return <Estado erro={erro} carregando />;
  return <Formulario produto={dados} categorias={categorias} />;
}

function linhasDe(produto?: ProdutoAdmin): LinhaVariacao[] {
  if (!produto) return [novaVariacao(0, "Único")];
  return produto.variacoes.map((v) => ({
    ...v,
    chave: v.id,
    cor_hex: v.cor_hex ?? "",
    sku: v.sku ?? "",
    preco_adicional: escreverPreco(v.preco_adicional),
    estoque_minimo: String(v.estoque_minimo),
    estoque_inicial: "0",
  }));
}

function Formulario({ produto: inicial, categorias }: { produto?: ProdutoAdmin; categorias: CategoriaAdmin[] }) {
  const router = useRouter();
  const { avisar } = useLoja();
  const { enviando, erro, campos, enviar } = useEnvio();
  const [produto, setProduto] = useState(inicial);
  const [linhas, setLinhas] = useState(() => linhasDe(inicial));
  const [preco, setPreco] = useState(escreverPreco(inicial?.preco));
  const [promocao, setPromocao] = useState(escreverPreco(inicial?.preco_promocional));
  const [custo, setCusto] = useState(escreverPreco(inicial?.preco_compra ?? "0"));
  const proxima = useRef(-1);
  const [alterado, setAlterado] = useState(false);
  useAvisoDeSaida(alterado);

  const mudarLinha = (chave: number, mudanca: Partial<LinhaVariacao>) =>
    setLinhas((atual) => atual.map((l) => (l.chave === chave ? { ...l, ...mudanca } : l)));

  function salvar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const corpo = {
      nome: f.get("nome"),
      marca: f.get("marca"),
      descricao: f.get("descricao"),
      categoria_id: Number(f.get("categoria_id")),
      preco: lerPreco(preco),
      preco_promocional: lerPreco(promocao) || null,
      preco_compra: lerPreco(custo) || "0",
      destaque: f.has("destaque"),
      ativo: f.has("ativo"),
      variacoes: linhas.map((l) => ({
        id: l.id ?? null,
        nome: l.nome,
        cor_hex: l.cor_hex,
        sku: l.sku,
        preco_adicional: lerPreco(l.preco_adicional) || "0",
        estoque_minimo: Number(l.estoque_minimo) || 0,
        estoque_inicial: l.id ? 0 : Number(l.estoque_inicial) || 0,
        ativa: l.ativa,
      })),
    };
    void enviar(async () => {
      const salvo = await api<ProdutoAdmin>(`/admin/produtos${produto ? `/${produto.id}` : ""}`, {
        metodo: produto ? "PUT" : "POST",
        corpo,
      });
      setAlterado(false);
      if (produto) {
        setProduto(salvo);
        setLinhas(linhasDe(salvo));
        avisar("Produto salvo");
      } else {
        avisar("Produto criado. Agora adicione as fotos.");
        router.replace(`/admin/produtos/${salvo.id}`);
      }
    });
  }

  async function arquivar() {
    if (!produto || !window.confirm(`Excluir “${produto.nome}”? Ele sai da loja e do painel.`)) return;
    const ok = await enviar(() => api(`/admin/produtos/${produto.id}`, { metodo: "DELETE" }));
    if (ok) {
      setAlterado(false);
      avisar("Produto excluído");
      router.push("/admin/produtos");
    }
  }

  const venda = Number(lerPreco(promocao) || lerPreco(preco));
  const compra = Number(lerPreco(custo));
  const margem = venda > 0 && compra > 0 ? venda - compra : null;

  const categoriaAtiva = categorias.find((c) => c.id === produto?.categoria_id)?.ativa ?? false;
  const visivelNaLoja = Boolean(
    produto && produto.ativo && categoriaAtiva && produto.variacoes.some((v) => v.ativa),
  );

  return (
    <>
      <Topo titulo={produto ? produto.nome : "Novo produto"}>
        {produto && visivelNaLoja && (
          <Link href={`/produto/${produto.slug}`} target="_blank" className="link py-1">
            Ver na loja
          </Link>
        )}
      </Topo>

      {produto && <Fotos key={produto.id} produtoId={produto.id} iniciais={produto.imagens} />}

      <form method="post" onSubmit={salvar} onChange={() => setAlterado(true)} className="space-y-6">
        <section className="cartao grid gap-4 p-6 md:grid-cols-2">
          <h2 className="text-xl md:col-span-2">Dados</h2>
          <Campo rotulo="Nome" name="nome" defaultValue={produto?.nome} required minLength={2} maxLength={150} erro={campos.nome} className="md:col-span-2" />
          <Campo rotulo="Marca" name="marca" defaultValue={produto?.marca} required maxLength={100} erro={campos.marca} />
          <Selecao rotulo="Categoria" name="categoria_id" defaultValue={produto?.categoria_id ?? ""} required erro={campos.categoria_id}>
            <option value="" disabled>
              Escolha
            </option>
            {categorias.map((c) => (
              <option key={c.id} value={c.id}>
                {c.nome}
                {!c.ativa && " (inativa)"}
              </option>
            ))}
          </Selecao>
          <CampoTexto rotulo="Descrição" name="descricao" defaultValue={produto?.descricao} rows={5} maxLength={5000} erro={campos.descricao} className="md:col-span-2" />
          <div className="flex flex-wrap gap-x-8 gap-y-2 md:col-span-2">
            <Marcar nome="ativo" rotulo="Visível na loja" inicial={produto?.ativo ?? true} />
            <Marcar nome="destaque" rotulo="Destacar na página inicial" inicial={produto?.destaque ?? false} />
          </div>
        </section>

        <section className="cartao grid gap-4 p-6 md:grid-cols-3">
          <h2 className="text-xl md:col-span-3">Preço</h2>
          <CampoReais rotulo="Preço de venda (R$)" valor={preco} aoMudar={setPreco} erro={campos.preco} required />
          <CampoReais rotulo="Preço promocional (R$)" valor={promocao} aoMudar={setPromocao} erro={campos.preco_promocional ?? campos.geral} />
          <CampoReais rotulo="Preço de compra (R$)" valor={custo} aoMudar={setCusto} erro={campos.preco_compra} ajuda="Só aparece aqui no painel." />
          {margem !== null && Number.isFinite(margem) && (
            <p className={`md:col-span-3 ${margem < 0 ? "font-medium text-brasa" : "text-suave"}`}>
              {margem < 0 ? `Atenção: vende com prejuízo de ${reais(-margem)} por unidade.` : `Lucro bruto de ${reais(margem)} por unidade.`}
            </p>
          )}
        </section>

        <section className="cartao p-6">
          <h2 className="text-xl">Variações</h2>
          <p className="mt-1 mb-4 text-suave">
            Tamanho, cor, voltagem ou fragrância. Se o produto só tem uma versão, deixe “Único”.
          </p>
          <ul className="space-y-4">
            {linhas.map((l, i) => {
              const erroDe = (campo: string) => campos[`variacoes.${i}.${campo}`];
              return (
                <li key={l.chave} className="grid gap-4 rounded-xl bg-areia p-4 sm:grid-cols-2 lg:grid-cols-4">
                  <Campo rotulo="Nome" value={l.nome} onChange={(e) => mudarLinha(l.chave, { nome: e.target.value })} required maxLength={80} placeholder="Ex.: 200 ml, 220V" erro={erroDe("nome")} />
                  <CampoReais rotulo="Acréscimo (R$)" valor={l.preco_adicional} aoMudar={(v) => mudarLinha(l.chave, { preco_adicional: v })} erro={erroDe("preco_adicional")} />
                  <Campo rotulo="Código (SKU)" value={l.sku} onChange={(e) => mudarLinha(l.chave, { sku: e.target.value })} maxLength={60} erro={erroDe("sku")} />
                  <CampoCor valor={l.cor_hex} aoMudar={(cor_hex) => mudarLinha(l.chave, { cor_hex })} nome={l.nome} />
                  {l.id ? (
                    <div>
                      <p className="mb-1.5 font-medium">Em estoque</p>
                      <p className="flex min-h-11 items-center gap-3">
                        <strong>{l.estoque}</strong>
                        <Link href={`/admin/estoque?busca=${encodeURIComponent(produto?.nome ?? "")}`} className="link text-[0.9375rem]">
                          Movimentar
                        </Link>
                      </p>
                    </div>
                  ) : (
                    <Campo rotulo="Estoque inicial" type="number" min={0} max={99999} required value={l.estoque_inicial} onChange={(e) => mudarLinha(l.chave, { estoque_inicial: e.target.value })} erro={erroDe("estoque_inicial")} />
                  )}
                  <Campo rotulo="Avisar quando chegar a" type="number" min={0} max={9999} required value={l.estoque_minimo} onChange={(e) => mudarLinha(l.chave, { estoque_minimo: e.target.value })} erro={erroDe("estoque_minimo")} />
                  <div className="flex items-end lg:col-span-2 lg:justify-end">
                    {l.id ? (
                      <label className="flex min-h-11 items-center gap-3">
                        <input type="checkbox" checked={l.ativa} onChange={(e) => mudarLinha(l.chave, { ativa: e.target.checked })} className="size-5 accent-cacau" />
                        À venda
                      </label>
                    ) : (
                      linhas.length > 1 && (
                        <button type="button" onClick={() => {
                            setLinhas((a) => a.filter((x) => x.chave !== l.chave));
                            setAlterado(true);
                          }} className="flex min-h-11 items-center gap-2 font-medium text-brasa hover:underline">
                          <Trash2 aria-hidden className="size-4" /> Remover
                        </button>
                      )
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
          <button type="button" onClick={() => setLinhas((a) => [...a, novaVariacao(proxima.current--)])} className="botao botao-claro mt-4">
            <Plus aria-hidden className="size-4" /> Adicionar variação
          </button>
          <div className="mt-4 empty:hidden">{campos.variacoes && <Erro>{campos.variacoes}</Erro>}</div>
        </section>

        <Erro>{erro}</Erro>
        <div className="sticky bottom-0 z-10 -mx-4 flex flex-wrap items-center gap-3 border-t border-linha bg-creme px-4 py-3 md:-mx-8 md:px-8">
          <button disabled={enviando} className="botao botao-coral">
            {enviando ? "Salvando…" : produto ? "Salvar produto" : "Criar produto"}
          </button>
          {produto && (
            <button type="button" onClick={arquivar} disabled={enviando} className="botao ml-auto text-brasa hover:underline">
              Excluir produto
            </button>
          )}
        </div>
      </form>
    </>
  );
}

function Marcar({ nome, rotulo, inicial }: { nome: string; rotulo: string; inicial: boolean }) {
  return (
    <label className="flex min-h-11 items-center gap-3">
      <input type="checkbox" name={nome} defaultChecked={inicial} className="size-5 accent-cacau" />
      {rotulo}
    </label>
  );
}

function CampoReais({
  valor,
  aoMudar,
  ...resto
}: {
  rotulo: string;
  valor: string;
  aoMudar: (v: string) => void;
  erro?: string;
  ajuda?: string;
  required?: boolean;
}) {
  return (
    <Campo
      {...resto}
      value={valor}
      onChange={(e) => aoMudar(e.target.value.replace(/[^\d.,]/g, ""))}
      inputMode="decimal"
      placeholder="0,00"
    />
  );
}

function CampoCor({ valor, aoMudar, nome }: { valor: string; aoMudar: (v: string) => void; nome: string }) {
  return (
    <fieldset>
      <legend className="mb-1.5 font-medium">
        Cor <span className="font-normal text-suave">(opcional)</span>
      </legend>
      {valor ? (
        <div className="flex items-center gap-2">
          <input type="color" aria-label={`Cor de ${nome || "variação"}`} value={valor} onChange={(e) => aoMudar(e.target.value)} className="h-11 w-20 rounded-lg border border-linha bg-branco p-1" />
          <button type="button" aria-label="Remover cor" onClick={() => aoMudar("")} className="grid size-11 place-items-center rounded-full hover:bg-branco">
            <X aria-hidden className="size-4" />
          </button>
        </div>
      ) : (
        <button type="button" onClick={() => aoMudar("#c96659")} className="min-h-11 font-medium underline underline-offset-4">
          Escolher cor
        </button>
      )}
    </fieldset>
  );
}

function Fotos({ produtoId, iniciais }: { produtoId: number; iniciais: Imagem[] }) {
  const { avisar } = useLoja();
  const [fotos, setFotos] = useState(iniciais);
  const [ocupado, setOcupado] = useState("");
  const [erro, setErro] = useState("");
  const base = `/admin/produtos/${produtoId}/imagens`;

  async function executar(rotulo: string, acao: () => Promise<void>) {
    setOcupado(rotulo);
    setErro("");
    try {
      await acao();
    } catch (e) {
      setErro(mensagemDe(e));
    } finally {
      setOcupado("");
    }
  }

  function enviar(e: React.ChangeEvent<HTMLInputElement>) {
    const arquivos = [...(e.target.files ?? [])];
    e.target.value = "";
    void executar("Enviando fotos…", async () => {
      for (const arquivo of arquivos) {
        const corpo = new FormData();
        corpo.set("arquivo", arquivo);
        const nova = await api<Imagem>(base, { metodo: "POST", corpo });
        setFotos((atual) => [...atual, nova]);
      }
      avisar(arquivos.length === 1 ? "Foto enviada" : "Fotos enviadas");
    });
  }

  function mover(indice: number, passo: number) {
    const nova = [...fotos];
    [nova[indice], nova[indice + passo]] = [nova[indice + passo], nova[indice]];
    void executar("Salvando ordem…", async () => {
      await api(`${base}/ordem`, { metodo: "PUT", corpo: { ids: nova.map((f) => f.id) } });
      setFotos(nova);
    });
  }

  function excluir(foto: Imagem) {
    if (!window.confirm("Excluir esta foto?")) return;
    void executar("Excluindo…", async () => {
      await api(`${base}/${foto.id}`, { metodo: "DELETE" });
      setFotos((atual) => atual.filter((f) => f.id !== foto.id));
    });
  }

  const acao = "grid size-9 place-items-center rounded-full hover:bg-areia disabled:opacity-30";
  return (
    <section className="cartao mb-6 p-6">
      <h2 className="text-xl">Fotos</h2>
      <p className="mt-1 text-suave">
        {ocupado || "A primeira foto é a capa. JPG, PNG ou WebP de até 8 MB, no máximo 8 fotos."}
      </p>
      <ul className="mt-4 flex flex-wrap gap-4">
        {fotos.map((f, i) => (
          <li key={f.id} className="w-32">
            {/* eslint-disable-next-line @next/next/no-img-element -- miniatura do painel, sem otimizador */}
            <img src={f.url} alt={`Foto ${i + 1}`} className="aspect-square w-full rounded-xl bg-areia object-cover" />
            <div className="mt-1 flex justify-between">
              <button type="button" aria-label={`Mover foto ${i + 1} para trás`} disabled={i === 0 || !!ocupado} onClick={() => mover(i, -1)} className={acao}>
                <ArrowLeft aria-hidden className="size-4" />
              </button>
              <button type="button" aria-label={`Excluir foto ${i + 1}`} disabled={!!ocupado} onClick={() => excluir(f)} className={acao}>
                <Trash2 aria-hidden className="size-4" />
              </button>
              <button type="button" aria-label={`Mover foto ${i + 1} para frente`} disabled={i === fotos.length - 1 || !!ocupado} onClick={() => mover(i, 1)} className={acao}>
                <ArrowRight aria-hidden className="size-4" />
              </button>
            </div>
          </li>
        ))}
        {fotos.length < 8 && (
          <li>
            <label className="grid size-32 place-items-center rounded-xl border-2 border-dashed border-[#a8968b] text-center text-sm font-medium has-focus-visible:outline-2 has-focus-visible:outline-brasa hover:bg-areia">
              <input type="file" accept="image/jpeg,image/png,image/webp" multiple disabled={!!ocupado} onChange={enviar} className="sr-only" />
              <span>
                <ImagePlus aria-hidden className="mx-auto mb-1 size-6" />
                Adicionar fotos
              </span>
            </label>
          </li>
        )}
      </ul>
      <div className="mt-4 empty:hidden">{erro && <Erro>{erro}</Erro>}</div>
    </section>
  );
}
