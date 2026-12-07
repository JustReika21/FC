# syntax=docker/dockerfile:1
FROM node:24.23.0-alpine AS dependencies
WORKDIR /app
COPY package*.json ./
RUN --mount=type=cache,target=/root/.npm npm ci

FROM dependencies AS source
COPY . .

FROM source AS test
CMD ["npm", "test"]

FROM source AS build
RUN npm run build

FROM caddy:2.11.9-builder-alpine AS caddy-build
ENV XCADDY_SETCAP=0
RUN --mount=type=cache,target=/go/pkg/mod \
    --mount=type=cache,target=/root/.cache/go-build \
    GOMAXPROCS=2 xcaddy build --with github.com/mholt/caddy-ratelimit@5625512f24f6f59d6f64fb3aafe5eecff0b286db

FROM caddy:2.11.9-alpine AS runtime
LABEL org.opencontainers.image.source="https://github.com/JustReika21/FC"
COPY --from=build /app/dist/ /srv/frontend/
COPY --from=gateway --chmod=0644 /Caddyfile /etc/caddy/Caddyfile

FROM runtime AS production
COPY --from=caddy-build /usr/bin/caddy /usr/bin/caddy
COPY --from=gateway --chmod=u=rwX,go=rX /rate_limits/ /etc/caddy/rate_limits/
RUN addgroup -S -g 10001 app \
    && adduser -S -D -H -u 10001 -G app app \
    && chown -R 10001:10001 /data /config \
    && chmod 0750 /data/caddy /config/caddy
USER 10001:10001
