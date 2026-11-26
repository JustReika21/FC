FROM node:24-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY . .
RUN npm run build

FROM caddy:2.11.9-alpine AS runtime
COPY --from=build /app/dist/ /srv/frontend/
