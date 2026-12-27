import type { Metadata } from "next";
import { DadosDaLoja } from "@/components/admin/dados-loja";

export const metadata: Metadata = { title: "Dados da loja" };

export default function Pagina() {
  return <DadosDaLoja />;
}
