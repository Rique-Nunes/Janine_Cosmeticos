import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Catalogo, type Busca } from "@/components/catalogo";
import { lerCategorias } from "@/lib/api-servidor";

type Props = { params: Promise<{ slug: string }>; searchParams: Promise<Busca> };

async function buscar(params: Props["params"]) {
  const { slug } = await params;
  return (await lerCategorias()).find((c) => c.slug === slug) ?? notFound();
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { nome, descricao, slug } = await buscar(params);
  return {
    title: nome,
    description: descricao || undefined,
    alternates: { canonical: `/categoria/${slug}` },
  };
}

export default async function PaginaCategoria({ params, searchParams }: Props) {
  const categoria = await buscar(params);
  return (
    <Catalogo
      titulo={categoria.nome}
      descricao={categoria.descricao}
      base={`/categoria/${categoria.slug}`}
      busca={await searchParams}
      categoria={categoria.slug}
    />
  );
}
