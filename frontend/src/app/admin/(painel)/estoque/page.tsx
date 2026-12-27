import type { Metadata } from "next";
import { Estoque } from "@/components/admin/estoque";

export const metadata: Metadata = { title: "Estoque" };

type Props = { searchParams: Promise<{ busca?: string | string[]; situacao?: string | string[] }> };

export default async function Pagina({ searchParams }: Props) {
  const { busca, situacao } = await searchParams;
  const texto = [busca].flat()[0]?.slice(0, 100) ?? "";
  const filtro = [situacao].flat()[0] ?? "";
  return (
    <Estoque
      key={`${texto}|${filtro}`}
      buscaInicial={texto}
      situacaoInicial={["baixo", "esgotado"].includes(filtro) ? filtro : "todos"}
    />
  );
}
