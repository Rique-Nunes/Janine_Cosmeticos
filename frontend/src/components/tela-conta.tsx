import { ArteProduto } from "./arte-produto";

/** Moldura das telas de entrar, cadastro e senha. */
export function TelaConta({
  titulo,
  descricao,
  children,
}: {
  titulo: string;
  descricao?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="largura grid items-stretch gap-10 pt-8 md:grid-cols-2 md:pt-12 lg:gap-16">
      <div aria-hidden className="hidden min-h-[34rem] grid-cols-2 gap-3 md:grid">
        <ArteProduto categoria="perfumes" className="h-full w-full rounded-t-[12rem] rounded-b-[2rem]" />
        <ArteProduto categoria="maquiagem" className="h-full w-full rounded-t-[2rem] rounded-b-[12rem]" />
      </div>
      <div className="mx-auto w-full max-w-md self-center py-4">
        <h1 className="text-4xl">{titulo}</h1>
        {descricao && <p className="mt-3 text-lg text-suave">{descricao}</p>}
        <div className="mt-7">{children}</div>
      </div>
    </div>
  );
}
