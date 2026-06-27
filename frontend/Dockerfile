# ---------- Stage 1: build del SPA con Vite ----------
FROM node:20-alpine AS build
WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
# En Docker la API se sirve bajo /api (nginx hace proxy al backend).
ENV VITE_API_BASE=/api
RUN npm run build

# ---------- Stage 2: nginx sirve dist + proxy /api ----------
FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
  CMD wget -q -O - http://127.0.0.1/ >/dev/null 2>&1 || exit 1
