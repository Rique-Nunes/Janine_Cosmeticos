import type { Metadata } from "next";
import { LojaProvider } from "@/components/loja";

export const metadata: Metadata = {
  title: { default: "Administração", template: "%s | Administração" },
  robots: { index: false, follow: false },
};

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return <LojaProvider>{children}</LojaProvider>;
}
