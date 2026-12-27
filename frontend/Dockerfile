FROM node:24-slim AS base
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /app

FROM base AS build
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Os dois valores ficam gravados no build. Mudou o domínio, refaça a imagem.
ARG NEXT_PUBLIC_URL_SITE
ARG API_INTERNAL_URL
RUN test -n "$NEXT_PUBLIC_URL_SITE" && test -n "$API_INTERNAL_URL" && npm run build

FROM base
ARG API_INTERNAL_URL
ENV NODE_ENV=production PORT=3000 HOSTNAME=0.0.0.0 API_INTERNAL_URL=$API_INTERNAL_URL
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s \
  CMD ["node", "-e", "fetch('http://127.0.0.1:3000/robots.txt').then(r=>process.exit(r.ok?0:1),()=>process.exit(1))"]
CMD ["node", "server.js"]
