import type { Metadata } from "next";
import { Catalogo, type Busca } from "@/components/catalogo";

export const metadata: Metadata = {
  title: "Todos os produtos",
  alternates: { canonical: "/produtos" },
};

export default async function Produtos({ searchParams }: { searchParams: Promise<Busca> }) {
  return <Catalogo titulo="Todos os produtos" base="/produtos" busca={await searchParams} />;
}
