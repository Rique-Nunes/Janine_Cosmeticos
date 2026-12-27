import type { Metadata } from "next";
import { Categorias } from "@/components/admin/categorias";

export const metadata: Metadata = { title: "Categorias" };

export default function Pagina() {
  return <Categorias />;
}
