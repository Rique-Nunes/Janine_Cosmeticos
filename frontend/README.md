# Site da Janine Cosméticos

Next.js (App Router), TypeScript e Tailwind 4. Instruções gerais no [README da raiz](../README.md).

| Comando | Para quê |
|---|---|
| `npm run dev` | Desenvolvimento em http://localhost:3000 (a API precisa estar no ar) |
| `npm run verificar` | Tipos |
| `npm run lint` | ESLint |
| `npm run build` | Build de produção |
| `npm run api` | Regera `src/lib/api-tipos.ts` a partir de `openapi.json` |

- `src/app/(loja)`: loja. As páginas de catálogo são renderizadas no servidor.
- `src/app/admin`: painel.
- `src/lib/api.ts`: chamadas do navegador. `src/lib/api-servidor.ts`: leituras no servidor.

Variáveis lidas no **build**: `API_INTERNAL_URL` (padrão `http://127.0.0.1:8000`) e `NEXT_PUBLIC_URL_SITE`.

Quando a API mudar, atualize `openapi.json` antes de `npm run api`, a partir da pasta `backend`:

```powershell
.venv\Scripts\python -c "import json, pathlib; from app.main import app; pathlib.Path('../frontend/openapi.json').write_text(json.dumps(app.openapi(), ensure_ascii=False), encoding='utf-8')"
```
