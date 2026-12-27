import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { Navegacao } from "@/components/admin/navegacao";
import { ler } from "@/lib/api-servidor";
import type { Usuario } from "@/lib/tipos";

/** Conveniência de navegação. Quem protege os dados é a API, em cada rota. */
export default async function PainelLayout({ children }: { children: React.ReactNode }) {
  const usuario = await ler<Usuario | null>("/auth/eu", (await cookies()).toString());
  if (usuario?.papel !== "admin") redirect("/admin/entrar");
  return (
    <div className="flex flex-1 flex-col lg:flex-row">
      <Navegacao nome={usuario.nome} />
      <main className="mx-auto w-full max-w-6xl min-w-0 flex-1 px-4 py-7 md:px-8 md:py-10">{children}</main>
    </div>
  );
}
