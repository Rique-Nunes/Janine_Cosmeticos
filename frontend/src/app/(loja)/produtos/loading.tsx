export default function Carregando() {
  return (
    <div className="largura pt-14" role="status">
      <span className="sr-only">Carregando…</span>
      <div aria-hidden className="animate-pulse">
        <div className="h-11 w-64 max-w-full rounded-xl bg-areia" />
        <div className="mt-9 grid grid-cols-2 gap-4 md:grid-cols-3 md:gap-6 xl:grid-cols-4">
          {Array.from({ length: 8 }, (_, i) => (
            <div key={i} className="aspect-[4/5] rounded-cartao bg-areia" />
          ))}
        </div>
      </div>
    </div>
  );
}
