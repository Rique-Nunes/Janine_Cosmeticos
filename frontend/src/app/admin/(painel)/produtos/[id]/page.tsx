import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { EditorProduto } from "@/components/admin/editor-produto";

export const metadata: Metadata = { title: "Editar produto" };

export default async function Editar({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d{1,9}$/.test(id)) notFound();
  return <EditorProduto id={Number(id)} />;
}
