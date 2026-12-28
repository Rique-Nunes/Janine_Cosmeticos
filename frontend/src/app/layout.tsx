import type { Metadata, Viewport } from "next";
import { Bricolage_Grotesque, Inter } from "next/font/google";
import { connection } from "next/server";
import { URL_SITE } from "@/lib/site";
import "./globals.css";

const texto = Inter({ subsets: ["latin"], variable: "--fonte-texto" });
const titulo = Bricolage_Grotesque({ subsets: ["latin"], variable: "--fonte-titulo" });

export const metadata: Metadata = {
  metadataBase: new URL(URL_SITE),
  title: { default: "Janine Cosméticos", template: "%s | Janine Cosméticos" },
  description: "Maquiagem, cabelos, perfumes, skincare e aparelhos de beleza.",
  openGraph: { siteName: "Janine Cosméticos", locale: "pt_BR", type: "website" },
};

export const viewport: Viewport = { themeColor: "#382820" };

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  // O nonce da CSP muda a cada visita: nenhuma página pode ficar pronta desde o build.
  await connection();
  return (
    <html lang="pt-BR" data-scroll-behavior="smooth" className={`${texto.variable} ${titulo.variable}`}>
      <body className="flex min-h-dvh flex-col font-sans">{children}</body>
    </html>
  );
}
