"use client";

import Image from "next/image";
import { useState } from "react";
import { ArteProduto } from "./arte-produto";

export function Galeria({ nome, imagens, categoria }: { nome: string; imagens: string[]; categoria: string }) {
  const [atual, setAtual] = useState(0);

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
        <Image
          key={imagens[atual]}
          src={imagens[atual]}
          alt={imagens.length > 1 ? `${nome}, foto ${atual + 1} de ${imagens.length}` : nome}
          fill
          preload
          sizes="(min-width: 1280px) 640px, (min-width: 768px) 50vw, 100vw"
          className="object-cover"
        />
      </div>
      {imagens.length > 1 && (
        <ul className="mt-3 flex flex-wrap gap-3">
          {imagens.map((url, i) => (
            <li key={url}>
              <button
                type="button"
                onClick={() => setAtual(i)}
                aria-label={`Ver foto ${i + 1}`}
                aria-pressed={i === atual}
                className="relative block size-16 overflow-hidden rounded-xl border-2 border-transparent aria-pressed:border-cacau"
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
