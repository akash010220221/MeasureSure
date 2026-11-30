# MeasureSure frontend: build the Vite app, then serve it with nginx.
# nginx also proxies /api and /admin to the backend so the app and the API share
# one origin (the SameSite=Strict refresh-token cookie depends on that).

# ── Build ──
FROM node:22-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY . .

# Public organisation details are baked in at build time (see .env.example).
ARG VITE_AUTHORITY_NAME=""
ARG VITE_HELPLINE=""
ARG VITE_SUPPORT_EMAIL=""
ARG VITE_OFFICE_ADDRESS=""
ARG VITE_OFFICE_HOURS=""
ENV VITE_AUTHORITY_NAME=$VITE_AUTHORITY_NAME \
    VITE_HELPLINE=$VITE_HELPLINE \
    VITE_SUPPORT_EMAIL=$VITE_SUPPORT_EMAIL \
    VITE_OFFICE_ADDRESS=$VITE_OFFICE_ADDRESS \
    VITE_OFFICE_HOURS=$VITE_OFFICE_HOURS

RUN npm run build

# ── Serve ──
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
