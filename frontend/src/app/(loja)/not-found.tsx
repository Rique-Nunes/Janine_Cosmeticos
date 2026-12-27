import Link from "next/link";

export default function NaoEncontrada() {
  return (
    <div className="largura pt-20 text-center">
      <h1 className="text-4xl">Não encontramos esta página</h1>
      <p className="mt-3 text-lg text-suave">O produto pode ter saído da loja ou o endereço mudou.</p>
      <Link href="/produtos" className="botao botao-coral mt-8">
        Ver todos os produtos
      </Link>
    </div>
  );
}
