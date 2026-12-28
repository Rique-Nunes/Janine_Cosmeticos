import type { Metadata } from "next";
import { DadosDaLoja } from "@/components/admin/dados-loja";
import { Seguranca } from "@/components/admin/seguranca";

export const metadata: Metadata = { title: "Dados da loja" };

export default function Pagina() {
  return (
    <>
      <DadosDaLoja />
      <Seguranca />
    </>
  );
}
