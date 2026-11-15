# syntax=docker/dockerfile:1
FROM node:24-bookworm-slim AS build
ENV PNPM_HOME=/pnpm
ENV PATH="$PNPM_HOME:$PATH"
RUN corepack enable && corepack prepare pnpm@11.19.0 --activate \
  && pnpm config set fetch-retries 5 \
  && pnpm config set fetch-retry-mintimeout 20000 \
  && pnpm config set fetch-retry-maxtimeout 120000 \
  && pnpm config set network-concurrency 8
WORKDIR /app

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml tsconfig.json tsconfig.build.json .npmrc ./
COPY patches ./patches
COPY apps/mobile/package.json ./apps/mobile/package.json
COPY apps/worker/package.json ./apps/worker/package.json
# Domain/integrations/backends are source-imported by the build; keep manifest dirs present.
RUN mkdir -p packages/domain packages/integrations packages/backends
COPY packages ./packages
COPY apps/server ./apps/server

RUN --mount=type=cache,id=openmuse-pnpm,target=/pnpm/store pnpm install --frozen-lockfile
RUN pnpm build:server

FROM node:24-bookworm-slim AS runtime
ENV NODE_ENV=production
ENV PNPM_HOME=/pnpm
ENV PATH="$PNPM_HOME:$PATH"
RUN corepack enable && corepack prepare pnpm@11.19.0 --activate \
  && pnpm config set fetch-retries 5 \
  && pnpm config set fetch-retry-mintimeout 20000 \
  && pnpm config set fetch-retry-maxtimeout 120000 \
  && pnpm config set network-concurrency 8 \
  && apt-get update && apt-get install -y --no-install-recommends ca-certificates docker.io \
  && rm -rf /var/lib/apt/lists/*
WORKDIR /app

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc ./
COPY patches ./patches
COPY apps/mobile/package.json ./apps/mobile/package.json
COPY apps/worker/package.json ./apps/worker/package.json
RUN mkdir -p packages/domain packages/integrations packages/backends
COPY packages ./packages

RUN --mount=type=cache,id=openmuse-pnpm,target=/pnpm/store pnpm install --frozen-lockfile --prod

COPY --from=build /app/dist ./dist

# PGlite + document/signing data live under DATA_DIR (mounted volume).
RUN mkdir -p /data && chown node:node /data
USER node

ENV HOST=0.0.0.0
ENV PORT=8787
ENV DATA_DIR=/data/openmuse
EXPOSE 8787

CMD ["node", "dist/apps/server/src/index.js"]
