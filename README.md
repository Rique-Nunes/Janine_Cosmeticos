# Janine Cosméticos

Loja virtual de cosméticos e produtos de beleza, com painel administrativo.

- **`backend/`**: API em Python (FastAPI, SQLAlchemy, PostgreSQL)
- **`frontend/`**: loja e painel em Next.js
- **[`TAREFAS.md`](TAREFAS.md)**: o que falta, incluindo checkout e pagamento

Loja e API ficam no mesmo domínio: `/api` e `/media` vão para o FastAPI e o restante para o Next.js.

## Rodar no computador

Requisitos: Python 3.14 e Node 24. O PostgreSQL de desenvolvimento é instalado junto com as dependências Python. Os comandos são para PowerShell.

Primeira vez, na pasta `backend`:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python scripts/dev_db.py start
.venv\Scripts\python -m alembic upgrade head
.venv\Scripts\python -m app.seed
.venv\Scripts\python -m app.cli criar-admin --nome "Seu nome" --email voce@exemplo.com
```

E na pasta `frontend`: `npm ci`.

No dia a dia, você pode subir tudo com um único comando na raiz:

```powershell
.\dev.ps1
```

Outras opções úteis: `.\dev.ps1 -Setup` (primeira vez: deps, banco, seed e admin), `-Janelas` (logs separados), `-Abrir` (abre o navegador), `-Status` e `-Parar`.

Ou, manualmente em dois terminais:

```powershell
# pasta backend
.venv\Scripts\python scripts/dev_db.py start
.venv\Scripts\python -m uvicorn app.main:app --port 8000 --reload
```

```powershell
# pasta frontend
npm run dev
```

Loja em http://localhost:3000 e painel em http://localhost:3000/admin.

Sem chave do Resend, os links de e-mail aparecem no terminal da API. Para configurar algo, copie `backend/.env.example` para `backend/.env`.

### Conferir antes de publicar

```powershell
# pasta backend, com o banco de desenvolvimento no ar
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m pytest -n 4
```

```powershell
# pasta frontend
npm run verificar
npm run lint
npm run build
```

A cada envio para a `main`, o GitHub repete essas checagens, monta as imagens Docker e testa o site no ar ([`verificar.yml`](.github/workflows/verificar.yml)). Ele não publica nada na VPS.

## Publicar na VPS

O `docker-compose.yml` da VPS contém outros projetos e fica fora do Git. Edite-o direto no servidor, **depois de fazer uma cópia dele**.

### 1. Banco no PostgreSQL compartilhado

Atalho: `sudo bash /opt/janine-cosmeticos/backend/scripts/preparar_vps.sh` faz os passos 1 e 2. À mão:

Gere uma senha só com letras e números (`openssl rand -hex 24`), porque ela também entra em uma URL. Abra o `psql` com o usuário administrador do servidor:

```bash
docker exec -it postgres-vdb sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

```sql
CREATE ROLE janine LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
\password janine
CREATE DATABASE janine OWNER janine;
REVOKE ALL ON DATABASE janine FROM PUBLIC;
```

O comando `\password` pede a senha sem gravá-la no histórico.

### 2. Variáveis

Crie `/opt/janine-cosmeticos/backend/.env.production` e restrinja a leitura com `chmod 600`:

```dotenv
AMBIENTE=producao
DATABASE_URL=postgresql+psycopg://janine:SENHA_GERADA@postgres:5432/janine
URL_PUBLICA=https://janine-cosmeticos.symbionlab.com.br
RESEND_API_KEY=
EMAIL_REMETENTE=Janine Cosméticos <nao-responda@DOMINIO_VERIFICADO>
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
```

`URL_PUBLICA` precisa ser o endereço principal, com `https://`. A API recusa cadastros e logins feitos por outro endereço, e por isso o segundo domínio é redirecionado para ele no bloco abaixo.

### 3. Serviços

No `docker-compose.yml`, troque `janine-db` e `janine-cosmeticos` por:

```yaml
  janine-api:
    build:
      context: ${JANINE_PATH:-/opt/janine-cosmeticos}/backend
    image: janine-api:${TAG_JANINE_API:-latest}
    container_name: janine-api
    restart: always
    depends_on:
      - postgres
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    read_only: true
    pids_limit: 200
    tmpfs:
      - /tmp:size=64m
    env_file:
      - ${JANINE_PATH:-/opt/janine-cosmeticos}/backend/.env.production
    volumes:
      - janine_media:/srv/media
    labels:
      - traefik.enable=true
      - traefik.http.routers.janine-api.rule=Host(`janine-cosmeticos.symbionlab.com.br`) && (PathPrefix(`/api`) || PathPrefix(`/media`))
      - traefik.http.routers.janine-api.priority=100
      - traefik.http.routers.janine-api.entrypoints=web,websecure
      - traefik.http.routers.janine-api.tls=true
      - traefik.http.routers.janine-api.tls.certresolver=mytlschallenge
      - traefik.http.services.janine-api.loadbalancer.server.port=8000
      - traefik.http.routers.janine-api.middlewares=janine-ritmo,janine-simultaneos
      # Primeira barreira contra excesso de acessos. O código tem limites próprios, por ação.
      - traefik.http.middlewares.janine-ritmo.ratelimit.average=30
      - traefik.http.middlewares.janine-ritmo.ratelimit.burst=120
      - traefik.http.middlewares.janine-ritmo.ratelimit.sourcecriterion.ipstrategy.ipv6subnet=64
      - traefik.http.middlewares.janine-simultaneos.inflightreq.amount=40
      - traefik.http.middlewares.janine-simultaneos.inflightreq.sourcecriterion.ipstrategy.ipv6subnet=64
    deploy:
      resources:
        limits:
          memory: 512M
        reservations:
          memory: 128M

  janine-site:
    build:
      context: ${JANINE_PATH:-/opt/janine-cosmeticos}/frontend
      args:
        NEXT_PUBLIC_URL_SITE: https://janine-cosmeticos.symbionlab.com.br
        API_INTERNAL_URL: http://janine-api:8000
    image: janine-site:${TAG_JANINE_SITE:-latest}
    container_name: janine-site
    restart: always
    depends_on:
      - janine-api
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    read_only: true
    pids_limit: 200
    tmpfs:
      - /tmp:size=16m
      - /app/.next/cache:uid=1000,gid=1000,size=128m
    labels:
      - traefik.enable=true
      - traefik.http.routers.janine-site.rule=Host(`janine-cosmeticos.symbionlab.com.br`)
      - traefik.http.routers.janine-site.priority=10
      - traefik.http.routers.janine-site.entrypoints=web,websecure
      - traefik.http.routers.janine-site.tls=true
      - traefik.http.routers.janine-site.tls.certresolver=mytlschallenge
      - traefik.http.routers.janine-site.service=janine-site
      - traefik.http.routers.janine-site.middlewares=janine-ritmo,janine-simultaneos
      - traefik.http.services.janine-site.loadbalancer.server.port=3000
      # Segundo domínio: redireciona para o principal
      - traefik.http.routers.janine-outro.rule=Host(`janine-cosmeticos.symbion.com.br`)
      - traefik.http.routers.janine-outro.entrypoints=web,websecure
      - traefik.http.routers.janine-outro.tls=true
      - traefik.http.routers.janine-outro.tls.certresolver=mytlschallenge
      - traefik.http.routers.janine-outro.service=janine-site
      - traefik.http.routers.janine-outro.middlewares=janine-principal
      - traefik.http.middlewares.janine-principal.redirectregex.regex=^https?://[^/]+/(.*)
      - traefik.http.middlewares.janine-principal.redirectregex.replacement=https://janine-cosmeticos.symbionlab.com.br/$${1}
    deploy:
      resources:
        limits:
          memory: 512M
        reservations:
          memory: 128M
```

Em `volumes:`, acrescente `janine_media:`. **Mantenha `janine_db_data:`** até validar o site novo.

Se o domínio principal mudar, troque-o em três lugares: `.env.production`, os `args` do `janine-site` e as regras do Traefik. Depois refaça as duas imagens.

### 4. Subir

```bash
docker compose config --quiet
docker compose build janine-api janine-site
docker stop janine-cosmeticos janine-db
docker compose up -d janine-api janine-site
docker compose logs -f janine-api
```

As tabelas são criadas quando a API inicia. Crie então o primeiro administrador, que digita a própria senha:

```bash
docker exec -it janine-api python -m app.cli criar-admin --nome "Janine" --email EMAIL_DA_CLIENTE
```

O mesmo comando troca a senha de um administrador existente. A senha precisa de ao menos 12 caracteres.

No primeiro acesso, ative a verificação em duas etapas em **Loja > Segurança do seu acesso**. Para quem perder o celular e os códigos de recuperação:

```bash
docker exec -it janine-api python -m app.cli desativar-2fa --email EMAIL_DA_CLIENTE
```

**Para voltar atrás:** restaure a cópia do `docker-compose.yml`, pare `janine-api` e `janine-site` e inicie os contêineres antigos com `docker start janine-db janine-cosmeticos`.

### 5. Backup

São duas partes: o banco `janine` e o volume `janine_media`, que guarda as fotos.

```bash
docker exec postgres-vdb sh -c 'pg_dump -U "$POSTGRES_USER" -Fc janine' > janine-$(date +%F).dump
docker exec janine-api tar -C /srv -cf - media > janine-media-$(date +%F).tar
```

## Segurança

- **Limites por IP.** A API aceita, por minuto, 300 leituras, 60 buscas e 60 escritas ([`limites.py`](backend/app/limites.py)); o site, 600 páginas ([`limite.ts`](frontend/src/lib/limite.ts)). Login, cadastro e e-mails têm limites menores. As contagens gerais ficam na memória: rode **um** processo de cada.
- **Quem está atrás do proxy.** A API só acredita em `X-Forwarded-For` vindo da rede interna (`REDES_CONFIAVEIS`, no Dockerfile). Com Cloudflare na frente, inclua as redes dela em `forwardedHeaders.trustedIPs` do Traefik; sem isso, todos os visitantes contam como um só IP.
- **Registro.** `docker logs janine-api 2>&1 | grep janine.seguranca` mostra logins recusados, bloqueios e trocas de senha, sem e-mails.
- **Scripts de terceiros** (chat, métricas, pagamento) são barrados pela CSP até entrarem em [`proxy.ts`](frontend/src/proxy.ts).

## Testar com Docker, sem Traefik

```bash
POSTGRES_PASSWORD=$(openssl rand -hex 16) docker compose -f docker-compose.standalone.yml up --build
```

Abre em http://localhost:8080. A senha vale para o volume criado na primeira vez: guarde-a ou apague os volumes antes de repetir com outra.

## Login com Google

1. No Google Cloud Console, crie um cliente OAuth do tipo **Aplicativo da Web**.
2. Cadastre o URI de redirecionamento `{URL_PUBLICA}/api/auth/google/callback`.
3. Preencha `GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET` e recrie a API com `docker compose up -d janine-api`.

O botão só aparece quando os dois valores existem. Administradores entram apenas com e-mail e senha.
