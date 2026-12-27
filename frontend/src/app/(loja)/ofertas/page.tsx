import type { Metadata } from "next";
import { Catalogo, type Busca } from "@/components/catalogo";

export const metadata: Metadata = { title: "Ofertas", alternates: { canonical: "/ofertas" } };

export default async function Ofertas({ searchParams }: { searchParams: Promise<Busca> }) {
  return (
    <Catalogo
      titulo="Ofertas"
      descricao="Produtos com preço reduzido agora."
      base="/ofertas"
      busca={await searchParams}
      ofertas
    />
  );
}
