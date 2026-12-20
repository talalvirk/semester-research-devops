<?php

declare(strict_types=1);

namespace App\Http;

/** Minimal method + path router with {param} placeholders. */
final class Router
{
    /** @var list<array{method: string, regex: string, names: list<string>, handler: callable(Request): Response}> */
    private array $routes = [];

    /** @param callable(Request): Response $handler */
    public function add(string $method, string $pattern, callable $handler): void
    {
        preg_match_all('/\{(\w+)\}/', $pattern, $m);
        $regex = '#^' . preg_replace('/\{\w+\}/', '([^/]+)', $pattern) . '$#';
        $this->routes[] = [
            'method' => strtoupper($method),
            'regex' => $regex,
            'names' => $m[1],
            'handler' => $handler,
        ];
    }

    public function dispatch(Request $request): Response
    {
        $pathMatched = false;
        foreach ($this->routes as $route) {
            if (!preg_match($route['regex'], $request->path, $matches)) {
                continue;
            }
            $pathMatched = true;
            if ($route['method'] !== $request->method) {
                continue;
            }
            $params = [];
            foreach ($route['names'] as $i => $name) {
                $params[$name] = rawurldecode($matches[$i + 1]);
            }

            return ($route['handler'])($request->withRouteParams($params));
        }

        if ($pathMatched) {
            throw new HttpException(405, 'Method not allowed.');
        }
        throw new HttpException(404, 'Route not found.');
    }
}
