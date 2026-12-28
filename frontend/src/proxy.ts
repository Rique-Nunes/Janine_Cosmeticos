import { NextResponse, type NextRequest } from "next/server";
import { espera, ipDoVisitante } from "@/lib/limite";

const emDev = process.env.NODE_ENV === "development";

/**
 * Só executa script que o próprio servidor marcou nesta resposta. Um script injetado na
 * página, por exemplo para copiar dados digitados, é barrado pelo navegador.
 */
function politica(nonce: string): string {
  return [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${emDev ? " 'unsafe-eval'" : ""}`,
    // Cores de produto e animações usam o atributo style.
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "font-src 'self'",
    // O CEP é consultado pelo navegador, na página da conta.
    `connect-src 'self' https://viacep.com.br${emDev ? " ws:" : ""}`,
    "frame-src 'none'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}

export function proxy(request: NextRequest) {
  const imagem = request.nextUrl.pathname === "/_next/image";
  if (!emDev) {
    const ip = ipDoVisitante(request.headers.get("x-forwarded-for"));
    const segundos = espera(imagem ? "imagem" : "pagina", ip);
    if (segundos) {
      return new NextResponse(`Muitos acessos em pouco tempo. Tente de novo em ${segundos} s.`, {
        status: 429,
        headers: { "Content-Type": "text/plain; charset=utf-8", "Retry-After": String(segundos) },
      });
    }
  }
  if (imagem) return NextResponse.next();

  const csp = politica(btoa(crypto.randomUUID()));
  // O Next.js lê o nonce deste cabeçalho da requisição e o aplica nos próprios scripts.
  const headers = new Headers(request.headers);
  headers.set("Content-Security-Policy", csp);
  const resposta = NextResponse.next({ request: { headers } });
  resposta.headers.set("Content-Security-Policy", csp);
  return resposta;
}

// A API e as fotos têm limite e cabeçalhos próprios, no FastAPI.
export const config = { matcher: "/((?!api/|media/|_next/static/).*)" };
