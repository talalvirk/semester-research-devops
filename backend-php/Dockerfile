# PHP backend API (PHP 8.3 + Apache), multi-stage build

# Stage 1: install production Composer dependencies
FROM composer:2 AS vendor
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-interaction --no-progress --prefer-dist \
        --no-scripts --optimize-autoloader --ignore-platform-req=ext-*
COPY src ./src
RUN composer dump-autoload --no-dev --optimize --classmap-authoritative

# Stage 2: runtime
FROM php:8.3-apache
ENV APP_VERSION=1.0.0 \
    DB_PATH=/var/www/data/app.sqlite
RUN a2enmod headers \
    && printf 'expose_php = Off\ndisplay_errors = Off\nlog_errors = On\n' > /usr/local/etc/php/conf.d/app.ini \
    && echo 'ServerTokens Prod' >> /etc/apache2/conf-available/security.conf
COPY docker/apache-vhost.conf /etc/apache2/sites-available/000-default.conf
WORKDIR /var/www/html
COPY --from=vendor /app/vendor ./vendor
COPY src ./src
COPY public ./public
COPY config ./config
COPY data ./data
RUN mkdir -p /var/www/data && chown -R www-data:www-data /var/www/data
VOLUME ["/var/www/data"]
EXPOSE 80
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
  CMD php -r 'exit(@file_get_contents("http://127.0.0.1/api/health") === false ? 1 : 0);'
