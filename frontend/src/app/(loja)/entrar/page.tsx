import type { Metadata } from "next";
import { FormularioEntrar } from "@/components/formularios-conta";
import { TelaConta } from "@/components/tela-conta";
import { ler } from "@/lib/api-servidor";
import { caminhoInterno } from "@/lib/formato";

export const metadata: Metadata = { title: "Entrar", robots: { index: false } };

type Props = { searchParams: Promise<{ proximo?: string | string[]; erro?: string }> };

export default async function Entrar({ searchParams }: Props) {
  const { proximo, erro } = await searchParams;
  const opcoes = await ler<{ google: boolean }>("/auth/opcoes");
  return (
    <TelaConta titulo="Que bom ter você aqui" descricao="Entre para continuar.">
      <FormularioEntrar
        google={opcoes?.google ?? false}
        proximo={caminhoInterno([proximo].flat()[0])}
        erroInicial={
          erro === "google" ? "Não foi possível entrar com o Google. Tente de novo ou use seu e-mail." : undefined
        }
      />
    </TelaConta>
  );
}
