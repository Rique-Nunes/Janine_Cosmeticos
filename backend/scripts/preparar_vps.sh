#!/usr/bin/env bash
# Cria o usuário e o banco PostgreSQL da Janine Cosméticos dentro do contêiner
# compartilhado (postgres-vdb) e gera backend/.env.production com senha aleatória.
#
# Uso na VPS:
#   sudo bash /opt/janine-cosmeticos/backend/scripts/preparar_vps.sh
#
# Variáveis opcionais:
#   CONTAINER_PG=postgres-vdb
#   DB_NAME=janine
#   DB_USER=janine
#   URL_PUBLICA=https://janine-cosmeticos.symbionlab.com.br
#   ENV_FILE=/opt/janine-cosmeticos/backend/.env.production
#   DEPLOY_USER=deploy
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

CONTAINER_PG="${CONTAINER_PG:-postgres-vdb}"
DB_NAME="${DB_NAME:-janine}"
DB_USER="${DB_USER:-janine}"
URL_PUBLICA="${URL_PUBLICA:-https://janine-cosmeticos.symbionlab.com.br}"
ENV_FILE="${ENV_FILE:-$BACKEND_DIR/.env.production}"
DEPLOY_USER="${DEPLOY_USER:-deploy}"

RECRIAR_ENV=false
if [[ "${1:-}" == "--recriar-env" ]]; then
  RECRIAR_ENV=true
fi

# Validação simples dos identificadores usados no SQL.
if [[ ! "$DB_NAME" =~ ^[a-z_][a-z0-9_]*$ ]] || [[ ! "$DB_USER" =~ ^[a-z_][a-z0-9_]*$ ]]; then
  echo "Erro: DB_NAME e DB_USER devem conter apenas letras minúsculas, números e _." >&2
  exit 1
fi

if ! docker inspect --format '{{.State.Running}}' "$CONTAINER_PG" 2>/dev/null | grep -q '^true$'; then
  echo "Erro: contêiner '$CONTAINER_PG' não está em execução." >&2
  exit 1
fi

if [[ -f "$ENV_FILE" && "$RECRIAR_ENV" == false ]]; then
  echo "Aviso: '$ENV_FILE' já existe. Nada foi alterado."
  echo "Se quiser gerar uma nova senha e sobrescrever o arquivo, rode com --recriar-env."
  exit 0
fi

# Lê uma chave do arquivo atual, para não perder o que já foi preenchido nele.
valor_atual() {
  [[ -f "$ENV_FILE" ]] || return 0
  sed -n "s/^$1=//p" "$ENV_FILE" | tail -n 1
}

consultar() {
  docker exec -i "$CONTAINER_PG" sh -c \
    'psql -v ON_ERROR_STOP=1 -At -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<<"$1"
}

# Trocar a senha de um usuário que já existe pode derrubar outro projeto do servidor.
PRIVILEGIADO="$(consultar "SELECT rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication FROM pg_roles WHERE rolname = '$DB_USER';")"
if [[ "$PRIVILEGIADO" == "t" ]]; then
  echo "Erro: o usuário '$DB_USER' já existe e tem poderes de administração. Escolha outro DB_USER." >&2
  exit 1
fi
if [[ "$PRIVILEGIADO" == "f" && "$RECRIAR_ENV" == false ]]; then
  echo "Erro: o usuário '$DB_USER' já existe neste servidor. Se ele é mesmo da Janine, rode" >&2
  echo "com --recriar-env para gerar uma senha nova." >&2
  exit 1
fi

# Só letras e números (hex): seguro tanto na URL quanto no SQL.
SENHA="$(openssl rand -hex 24)"

echo "==> Garantindo role '$DB_USER' e banco '$DB_NAME' em '$CONTAINER_PG'..."
# As duas primeiras linhas evitam que a senha vá para o log do PostgreSQL.
consultar "SET log_statement = 'none';
SET log_min_error_statement = 'panic';

SELECT format('CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE', '$DB_USER')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '$DB_USER') \gexec

ALTER ROLE \"$DB_USER\" WITH PASSWORD '$SENHA';

SELECT format('CREATE DATABASE %I OWNER %I', '$DB_NAME', '$DB_USER')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = '$DB_NAME') \gexec

REVOKE ALL ON DATABASE \"$DB_NAME\" FROM PUBLIC;" >/dev/null

echo "==> Gravando '$ENV_FILE' (permissão 600)..."
# Gravado antes do teste: a senha já mudou no banco e não pode se perder se algo falhar.
REMETENTE="$(valor_atual EMAIL_REMETENTE)"
RESEND="$(valor_atual RESEND_API_KEY)"
GOOGLE_ID="$(valor_atual GOOGLE_CLIENT_ID)"
GOOGLE_SEGREDO="$(valor_atual GOOGLE_CLIENT_SECRET)"
umask 077
if [[ -f "$ENV_FILE" ]]; then
  COPIA="$ENV_FILE.$(date +%Y%m%d-%H%M%S)"
  cp "$ENV_FILE" "$COPIA"
  echo "    Cópia do anterior em '$COPIA'."
fi
cat >"$ENV_FILE" <<ENV
AMBIENTE=producao
DATABASE_URL=postgresql+psycopg://$DB_USER:$SENHA@postgres:5432/$DB_NAME
URL_PUBLICA=$URL_PUBLICA
RESEND_API_KEY=$RESEND
EMAIL_REMETENTE=${REMETENTE:-Janine Cosméticos <nao-responda@DOMINIO_VERIFICADO>}
GOOGLE_CLIENT_ID=$GOOGLE_ID
GOOGLE_CLIENT_SECRET=$GOOGLE_SEGREDO
ENV
chmod 600 "$ENV_FILE"

# A senha entra pela entrada padrão: em argumentos ela apareceria na lista de processos.
# O teste usa o IP do contêiner porque, em 127.0.0.1, a imagem oficial não confere a senha.
conectar() {
  docker exec -i "$CONTAINER_PG" sh -c '
    read -r PGPASSWORD; export PGPASSWORD
    psql -v ON_ERROR_STOP=1 -h "$(hostname -i | cut -d" " -f1)" -U "$1" -d "$2" -c "SELECT 1"
  ' sh "$DB_USER" "$DB_NAME" <<<"$1" >/dev/null 2>&1
}

echo "==> Testando a senha nova..."
if ! conectar "$SENHA"; then
  echo "Erro: o banco recusou a senha nova. O arquivo foi gravado; veja 'docker logs $CONTAINER_PG'." >&2
  exit 1
fi
if conectar "senha-errada"; then
  echo "Aviso: este PostgreSQL aceita conexões da rede sem conferir a senha. Revise o pg_hba.conf." >&2
fi

if [[ "$(id -u)" -eq 0 ]] && id "$DEPLOY_USER" >/dev/null 2>&1; then
  chown "$DEPLOY_USER:$DEPLOY_USER" "$ENV_FILE"
fi

echo ""
echo "Pronto!"
echo "- Banco '$DB_NAME' e usuário '$DB_USER' configurados e testados."
echo "- Arquivo '$ENV_FILE' criado (senha não exibida por segurança)."
echo "- Próximo passo: edite '$ENV_FILE' quando tiver RESEND_API_KEY / Google OAuth e suba janine-api e janine-site."
