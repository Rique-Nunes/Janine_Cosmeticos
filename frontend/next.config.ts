import type { NextConfig } from "next";

// Lido no build: fica gravado na imagem Docker (ver frontend/Dockerfile).
const API = process.env.API_INTERNAL_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  images: {
    localPatterns: [
      { pathname: "/media/**", search: "" },
      { pathname: "/_next/static/media/**", search: "" },
    ],
  },
  turbopack: {
    root: __dirname,
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  // Em produção o Traefik envia /api e /media direto ao FastAPI. Estas regras
  // atendem o desenvolvimento e o otimizador de imagens.
  async rewrites() {
    return [
      { source: "/api/:caminho*", destination: `${API}/api/:caminho*` },
      { source: "/media/:caminho*", destination: `${API}/media/:caminho*` },
    ];
  },
  async headers() {
    return [
      {
        source: "/:caminho*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
          {
            key: "Content-Security-Policy",
            value: "frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'",
          },
        ],
      },
    ];
  },
};

export default nextConfig;
