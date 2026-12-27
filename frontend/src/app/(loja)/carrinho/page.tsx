import type { Metadata } from "next";
import { PaginaCarrinho } from "@/components/pagina-carrinho";

export const metadata: Metadata = { title: "Carrinho", robots: { index: false } };

export default function Carrinho() {
  return <PaginaCarrinho />;
}
