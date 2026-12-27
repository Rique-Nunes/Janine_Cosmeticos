import type { Metadata } from "next";
import { ListaProdutos } from "@/components/admin/lista-produtos";

export const metadata: Metadata = { title: "Produtos" };

export default function Produtos() {
  return <ListaProdutos />;
}
