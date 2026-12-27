import type { Metadata } from "next";
import { PaginaConta } from "@/components/pagina-conta";

export const metadata: Metadata = { title: "Minha conta", robots: { index: false } };

export default function Conta() {
  return <PaginaConta />;
}
