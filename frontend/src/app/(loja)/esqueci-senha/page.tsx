import type { Metadata } from "next";
import { FormularioEsqueci } from "@/components/formularios-conta";
import { TelaConta } from "@/components/tela-conta";

export const metadata: Metadata = { title: "Esqueci minha senha", robots: { index: false } };

export default function EsqueciSenha() {
  return (
    <TelaConta titulo="Esqueceu a senha?" descricao="Enviamos um link para você criar outra.">
      <FormularioEsqueci />
    </TelaConta>
  );
}
