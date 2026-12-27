import type { Metadata } from "next";
import { FormularioRedefinir } from "@/components/formularios-conta";
import { TelaConta } from "@/components/tela-conta";

export const metadata: Metadata = { title: "Criar nova senha", robots: { index: false } };

export default function RedefinirSenha() {
  return (
    <TelaConta titulo="Crie uma senha nova">
      <FormularioRedefinir />
    </TelaConta>
  );
}
