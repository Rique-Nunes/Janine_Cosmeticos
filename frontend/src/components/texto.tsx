/** Texto escrito no painel: linha em branco separa parágrafos e "# " inicia um subtítulo. */
export function Texto({ children }: { children: string }) {
  const blocos = children
    .replace(/\r\n?/g, "\n")
    // O subtítulo é um bloco próprio, mesmo sem linha em branco em volta.
    .replace(/^(#+ .*)$/gm, "\n\n$1\n\n")
    .split(/\n\s*\n/)
    .map((b) => b.trim())
    .filter(Boolean);
  return (
    <div className="mt-6 space-y-4 text-lg leading-relaxed wrap-anywhere">
      {blocos.map((bloco, i) =>
        /^#+ /.test(bloco) ? (
          <h2 key={i} className="pt-4 text-2xl">
            {bloco.replace(/^#+ /, "")}
          </h2>
        ) : (
          <p key={i} className="whitespace-pre-line">
            {bloco}
          </p>
        ),
      )}
    </div>
  );
}
