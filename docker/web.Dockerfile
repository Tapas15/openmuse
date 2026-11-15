# syntax=docker/dockerfile:1
FROM node:24-bookworm-slim AS build
ARG EXPO_PUBLIC_API_URL=http://localhost:8787
ENV EXPO_PUBLIC_API_URL=$EXPO_PUBLIC_API_URL
ENV PNPM_HOME=/pnpm
ENV PATH="$PNPM_HOME:$PATH"
RUN corepack enable && corepack prepare pnpm@11.19.0 --activate \
  && pnpm config set fetch-retries 5 \
  && pnpm config set fetch-retry-mintimeout 20000 \
  && pnpm config set fetch-retry-maxtimeout 120000 \
  && pnpm config set network-concurrency 8
WORKDIR /app

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml tsconfig.json .npmrc ./
COPY patches ./patches
COPY apps/mobile ./apps/mobile
COPY apps/worker/package.json ./apps/worker/package.json
RUN mkdir -p packages/domain packages/integrations packages/backends apps/server
COPY packages ./packages

RUN --mount=type=cache,id=openmuse-pnpm,target=/pnpm/store pnpm install --frozen-lockfile
RUN pnpm --dir apps/mobile exec expo export --platform web --output-dir dist/web --clear

FROM nginx:1.27-alpine
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/apps/mobile/dist/web /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
