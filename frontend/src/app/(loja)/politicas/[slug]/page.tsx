import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Texto } from "@/components/texto";
import { lerPagina } from "@/lib/api-servidor";

type Props = { params: Promise<{ slug: string }> };

const PAGINAS = ["privacidade", "trocas", "entrega"];

async function buscar({ params }: Props) {
  const { slug } = await params;
  const pagina = PAGINAS.includes(slug) ? await lerPagina(slug) : null;
  if (!pagina) notFound();
  return pagina;
}

export async function generateMetadata(props: Props): Promise<Metadata> {
  const pagina = await buscar(props);
  return { title: pagina.titulo, alternates: { canonical: `/politicas/${pagina.slug}` } };
}

export default async function Politica(props: Props) {
  const pagina = await buscar(props);
  return (
    <article className="largura max-w-3xl pt-10 md:pt-14">
      <h1 className="text-4xl md:text-5xl">{pagina.titulo}</h1>
      <Texto>{pagina.texto}</Texto>
    </article>
  );
}
