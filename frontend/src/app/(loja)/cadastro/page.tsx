import type { Metadata } from "next";
import { FormularioCadastro } from "@/components/formularios-conta";
import { TelaConta } from "@/components/tela-conta";
import { ler, lerLoja } from "@/lib/api-servidor";
import { caminhoInterno } from "@/lib/formato";

export const metadata: Metadata = { title: "Criar conta", robots: { index: false } };

type Props = { searchParams: Promise<{ proximo?: string | string[] }> };

export default async function Cadastro({ searchParams }: Props) {
  const { proximo } = await searchParams;
  const [opcoes, loja] = await Promise.all([ler<{ google: boolean }>("/auth/opcoes"), lerLoja()]);
  return (
    <TelaConta titulo="Crie sua conta" descricao="Leva menos de um minuto.">
      <FormularioCadastro
        google={opcoes?.google ?? false}
        proximo={caminhoInterno([proximo].flat()[0])}
        temPrivacidade={loja?.paginas.some((p) => p.slug === "privacidade") ?? false}
      />
    </TelaConta>
  );
}
