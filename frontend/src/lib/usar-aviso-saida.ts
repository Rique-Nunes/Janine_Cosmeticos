"use client";

import { useEffect } from "react";

/** Pede confirmação antes de sair da página com alterações não salvas. */
export function useAvisoDeSaida(alterado: boolean) {
  useEffect(() => {
    if (!alterado) return;

    const aoFechar = (e: BeforeUnloadEvent) => e.preventDefault();

    // Links internos não recarregam a página, então o navegador não avisa sozinho.
    // Na captura em window, o clique é barrado antes de chegar ao Next.
    const aoClicar = (e: MouseEvent) => {
      if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      const link = (e.target as Element).closest?.("a[href]");
      if (!link || link.getAttribute("target") === "_blank") return;
      if (window.confirm("Há alterações não salvas. Sair mesmo assim?")) return;
      e.preventDefault();
      e.stopPropagation();
    };

    window.addEventListener("beforeunload", aoFechar);
    window.addEventListener("click", aoClicar, true);
    return () => {
      window.removeEventListener("beforeunload", aoFechar);
      window.removeEventListener("click", aoClicar, true);
    };
  }, [alterado]);
}
