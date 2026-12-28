import { NextResponse, type NextRequest } from "next/server";
import { espera, ipDoVisitante } from "@/lib/limite";

export function proxy(request: NextRequest) {
  const imagem = request.nextUrl.pathname === "/_next/image";
  if (process.env.NODE_ENV === "production") {
    const ip = ipDoVisitante(request.headers.get("x-forwarded-for"));
    const segundos = espera(imagem ? "imagem" : "pagina", ip);
    if (segundos) {
      return new NextResponse(`Muitos acessos em pouco tempo. Tente de novo em ${segundos} s.`, {
        status: 429,
        headers: { "Content-Type": "text/plain; charset=utf-8", "Retry-After": String(segundos) },
      });
    }
  }
  return NextResponse.next();
}

// A API e as fotos têm limite próprio, no FastAPI.
export const config = { matcher: "/((?!api/|media/|_next/static/).*)" };
