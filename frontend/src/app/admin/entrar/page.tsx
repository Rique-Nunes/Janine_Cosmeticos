import type { Metadata } from "next";
import { EntrarAdmin } from "@/components/admin/entrar";
import { Logo } from "@/components/logo";

export const metadata: Metadata = { title: "Entrar" };

export default function Entrar() {
  return (
    <main className="grid flex-1 place-items-center bg-areia p-4">
      <div className="cartao w-full max-w-md p-7 md:p-9">
        <Logo />
        <h1 className="mt-7 mb-6 text-3xl">Administração</h1>
        <EntrarAdmin />
      </div>
    </main>
  );
}
