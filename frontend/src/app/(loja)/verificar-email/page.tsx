import type { Metadata } from "next";
import { ConfirmarEmail } from "@/components/formularios-conta";
import { TelaConta } from "@/components/tela-conta";

export const metadata: Metadata = { title: "Confirmar e-mail", robots: { index: false } };

export default function VerificarEmail() {
  return (
    <TelaConta titulo="Confirmação de e-mail">
      <ConfirmarEmail />
    </TelaConta>
  );
}
