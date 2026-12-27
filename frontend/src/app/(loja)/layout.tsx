import { Cabecalho } from "@/components/cabecalho";
import { LojaProvider } from "@/components/loja";
import { Rodape } from "@/components/rodape";
import { lerCategorias, lerLoja } from "@/lib/api-servidor";

export default async function LojaLayout({ children }: { children: React.ReactNode }) {
  // Sem as categorias o site ainda abre: o menu mostra só os links fixos.
  const [categorias, loja] = await Promise.all([lerCategorias().catch(() => []), lerLoja()]);
  return (
    <LojaProvider>
      <a
        href="#conteudo"
        className="botao botao-escuro sr-only z-50 focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
      >
        Pular para o conteúdo
      </a>
      <Cabecalho categorias={categorias} />
      <main id="conteudo" className="flex-1">
        {children}
      </main>
      <Rodape categorias={categorias} loja={loja} />
    </LojaProvider>
  );
}
