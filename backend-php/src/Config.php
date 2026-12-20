<?php

declare(strict_types=1);

namespace App;

/** Runtime configuration, read from environment variables (see .env.example). */
final class Config
{
    /** @param list<string> $corsAllowedOrigins */
    public function __construct(
        public readonly string $dbPath,
        public readonly string $mlServiceUrl,
        public readonly string $mlServiceToken,
        public readonly float $mlTimeoutSeconds,
        public readonly array $corsAllowedOrigins,
        public readonly string $catalogPath,
        public readonly string $schemaPath,
        public readonly int $tokenTtlSeconds,
        public readonly string $appVersion,
    ) {
    }

    public static function fromEnv(): self
    {
        $root = dirname(__DIR__);
        $origins = array_values(array_filter(array_map(
            'trim',
            explode(',', self::env('CORS_ALLOWED_ORIGINS', 'http://localhost,http://localhost:4200')),
        ), static fn (string $o): bool => $o !== ''));

        return new self(
            dbPath: self::env('DB_PATH', $root . '/var/app.sqlite'),
            mlServiceUrl: rtrim(self::env('ML_SERVICE_URL', 'http://ml-service:8000'), '/'),
            mlServiceToken: self::env('ML_SERVICE_TOKEN', ''),
            mlTimeoutSeconds: (float) self::env('ML_TIMEOUT_SECONDS', '15'),
            corsAllowedOrigins: $origins,
            catalogPath: self::env('CATALOG_PATH', $root . '/data/catalog.csv'),
            schemaPath: self::env('FEATURE_SCHEMA_PATH', $root . '/config/feature_schema.json'),
            tokenTtlSeconds: (int) self::env('TOKEN_TTL_SECONDS', '604800'),
            appVersion: self::env('APP_VERSION', '1.0.0'),
        );
    }

    private static function env(string $name, string $default): string
    {
        $value = getenv($name);

        return $value === false || $value === '' ? $default : $value;
    }
}
