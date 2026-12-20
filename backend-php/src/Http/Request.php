<?php

declare(strict_types=1);

namespace App\Http;

/**
 * Immutable HTTP request value object. Built from PHP globals in production and
 * constructed directly in tests.
 */
final class Request
{
    /**
     * @param array<string, string> $query
     * @param array<string, string> $headers lower-cased header names
     * @param array<string, string> $routeParams
     */
    public function __construct(
        public readonly string $method,
        public readonly string $path,
        public readonly array $query = [],
        public readonly array $headers = [],
        public readonly string $body = '',
        public readonly array $routeParams = [],
    ) {
    }

    public static function fromGlobals(): self
    {
        $uri = (string) ($_SERVER['REQUEST_URI'] ?? '/');
        $path = (string) (parse_url($uri, PHP_URL_PATH) ?? '/');
        $headers = [];
        foreach ($_SERVER as $key => $value) {
            if (str_starts_with((string) $key, 'HTTP_')) {
                $name = strtolower(str_replace('_', '-', substr((string) $key, 5)));
                $headers[$name] = (string) $value;
            }
        }
        if (isset($_SERVER['CONTENT_TYPE'])) {
            $headers['content-type'] = (string) $_SERVER['CONTENT_TYPE'];
        }
        // Apache may strip Authorization unless passed through; check the usual fallbacks.
        if (!isset($headers['authorization']) && isset($_SERVER['REDIRECT_HTTP_AUTHORIZATION'])) {
            $headers['authorization'] = (string) $_SERVER['REDIRECT_HTTP_AUTHORIZATION'];
        }
        $query = [];
        foreach ($_GET as $k => $v) {
            if (is_string($v)) {
                $query[(string) $k] = $v;
            }
        }

        return new self(
            strtoupper((string) ($_SERVER['REQUEST_METHOD'] ?? 'GET')),
            rtrim($path, '/') === '' ? '/' : rtrim($path, '/'),
            $query,
            $headers,
            (string) file_get_contents('php://input'),
        );
    }

    /** @param array<string, string> $params */
    public function withRouteParams(array $params): self
    {
        return new self($this->method, $this->path, $this->query, $this->headers, $this->body, $params);
    }

    public function header(string $name): ?string
    {
        return $this->headers[strtolower($name)] ?? null;
    }

    public function param(string $name): string
    {
        return $this->routeParams[$name] ?? '';
    }

    /**
     * Decode a JSON object body.
     *
     * @return array<string, mixed>
     */
    public function json(): array
    {
        if (trim($this->body) === '') {
            return [];
        }
        try {
            $data = json_decode($this->body, true, 32, JSON_THROW_ON_ERROR);
        } catch (\JsonException) {
            throw new HttpException(400, 'Request body must be valid JSON.');
        }
        if (!is_array($data) || array_is_list($data) && $data !== []) {
            throw new HttpException(400, 'Request body must be a JSON object.');
        }

        /** @var array<string, mixed> $data */
        return $data;
    }

    public function bearerToken(): ?string
    {
        $auth = $this->header('authorization');
        if ($auth === null || !preg_match('/^Bearer\s+(\S+)$/i', $auth, $m)) {
            return null;
        }

        return $m[1];
    }
}
