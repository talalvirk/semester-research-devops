# Angular frontend: multi-stage build (Node) -> static files served by nginx

# Stage 1: build the production bundle
FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npx ng build --configuration production

# Stage 2: serve with nginx
FROM nginx:1.29-alpine
ENV BACKEND_UPSTREAM=http://backend:80
COPY docker/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist/wildfire-ui/browser /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
  CMD wget -q -O /dev/null http://127.0.0.1/healthz || exit 1
