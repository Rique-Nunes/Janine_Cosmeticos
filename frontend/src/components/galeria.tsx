"use client";

import Image from "next/image";
import { useRef, useState } from "react";
import { ArteProduto } from "./arte-produto";

export function Galeria({ nome, imagens, categoria }: { nome: string; imagens: string[]; categoria: string }) {
  const [atual, setAtual] = useState(0);
  const trilho = useRef<HTMLUListElement>(null);

  function irPara(i: number) {
    const t = trilho.current;
    if (!t) return;
    const suave = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    t.scrollTo({ left: i * t.clientWidth, behavior: suave ? "smooth" : "instant" });
  }

  if (imagens.length === 0) {
    return (
      <div>
        <ArteProduto categoria={categoria} className="aspect-square w-full rounded-cartao md:aspect-[4/5]" />
        <p className="mt-2 text-sm text-suave">Imagem ilustrativa. A foto do produto chega em breve.</p>
      </div>
    );
  }
  return (
    <div>
      <div className="relative aspect-square overflow-hidden rounded-cartao bg-areia md:aspect-[4/5]">
        {/* Trilho com encaixe: no celular, as fotos passam com o dedo. */}
        <ul
          ref={trilho}
          onScroll={(e) => setAtual(Math.round(e.currentTarget.scrollLeft / e.currentTarget.clientWidth))}
          className="flex h-full snap-x snap-mandatory overflow-x-auto [scrollbar-width:none]"
        >
          {imagens.map((url, i) => (
            <li key={url} className="relative h-full w-full shrink-0 snap-center">
              <Image
                src={url}
                alt={imagens.length > 1 ? `${nome}, foto ${i + 1} de ${imagens.length}` : nome}
                fill
                preload={i === 0}
                sizes="(min-width: 1280px) 640px, (min-width: 768px) 50vw, 100vw"
                className="object-cover"
              />
            </li>
          ))}
        </ul>
        {imagens.length > 1 && (
          <span aria-hidden className="absolute right-3 bottom-3 rounded-full bg-cacau/80 px-3 py-1 text-sm text-branco">
            {atual + 1}/{imagens.length}
          </span>
        )}
      </div>
      {imagens.length > 1 && (
        <ul className="mt-3 flex flex-wrap gap-3">
          {imagens.map((url, i) => (
            <li key={url}>
              <button
                type="button"
                onClick={() => irPara(i)}
                aria-label={`Ver foto ${i + 1}`}
                aria-pressed={i === atual}
                className="relative block size-16 overflow-hidden rounded-xl border-2 border-transparent transition-colors aria-pressed:border-cacau"
              >
                <Image src={url} alt="" fill sizes="64px" className="object-cover" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
