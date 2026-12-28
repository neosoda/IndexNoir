# syntax=docker/dockerfile:1
FROM node:22-alpine AS construction
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
# Adresse publique : elle entre dans les URL canoniques, le plan du site et robots.txt.
ARG SITE_URL=http://localhost:8080
ENV SITE_URL=$SITE_URL ASTRO_TELEMETRY_DISABLED=1
RUN npm run build && node tools/verification/contenu.mjs

FROM nginxinc/nginx-unprivileged:1.29-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=construction /app/dist /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=4s --start-period=5s CMD wget -q -O /dev/null http://127.0.0.1:8080/sante || exit 1
