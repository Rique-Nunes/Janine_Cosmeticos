"use client";

export default function Falha({ retry }: { error: unknown; retry: () => void }) {
  return (
    <div className="largura pt-20 text-center">
      <h1 className="text-4xl">Não conseguimos carregar esta página</h1>
      <p className="mt-3 text-lg text-suave">Pode ser uma falha passageira. Tente de novo em instantes.</p>
      <button type="button" onClick={() => retry()} className="botao botao-coral mt-8">
        Tentar de novo
      </button>
    </div>
  );
}
