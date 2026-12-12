# Frontend JejakRoyalti: build Vite → disajikan Nginx (yang juga meneruskan /api ke backend)
# Node 22 dipakai karena Vite 8 butuh Node ≥ 20.19 / 22.12 (Node 20 sudah EOL April 2026).
FROM node:22-alpine AS bangun
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=bangun /app/dist /usr/share/nginx/html
EXPOSE 80
