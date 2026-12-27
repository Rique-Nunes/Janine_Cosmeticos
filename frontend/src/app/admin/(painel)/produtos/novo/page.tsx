import type { Metadata } from "next";
import { EditorProduto } from "@/components/admin/editor-produto";

export const metadata: Metadata = { title: "Novo produto" };

export default function Novo() {
  return <EditorProduto />;
}
