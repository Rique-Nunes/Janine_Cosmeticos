"use client";

import { useLinkStatus } from "next/link";
import { createPortal } from "react-dom";

/** Barra no topo enquanto a próxima página carrega. Usar dentro de um <Link>. */
export function SinalNavegacao() {
  const { pending } = useLinkStatus();
  if (!pending) return null;
  // No <body>, para não herdar animações e cortes do cartão clicado.
  return createPortal(<span aria-hidden className="barra-navegacao" />, document.body);
}
