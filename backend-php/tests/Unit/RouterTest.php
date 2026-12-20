<?php

declare(strict_types=1);

namespace App\Tests\Unit;

use App\Http\HttpException;
use App\Http\Request;
use App\Http\Response;
use App\Http\Router;
use PHPUnit\Framework\TestCase;

final class RouterTest extends TestCase
{
    public function testMatchesParamsAndMethods(): void
    {
        $router = new Router();
        $router->add('GET', '/api/items/{id}', static fn (Request $r): Response => Response::json(['id' => $r->param('id')]));

        self::assertSame(['id' => '42'], $router->dispatch(new Request('GET', '/api/items/42'))->data());

        try {
            $router->dispatch(new Request('POST', '/api/items/42'));
            self::fail('expected 405');
        } catch (HttpException $e) {
            self::assertSame(405, $e->status);
        }

        $this->expectException(HttpException::class);
        $router->dispatch(new Request('GET', '/api/nothing'));
    }

    public function testBearerTokenParsing(): void
    {
        self::assertSame('abc', (new Request('GET', '/', headers: ['authorization' => 'Bearer abc']))->bearerToken());
        self::assertNull((new Request('GET', '/', headers: ['authorization' => 'Basic abc']))->bearerToken());
    }

    public function testInvalidJsonBodyIs400(): void
    {
        $this->expectException(HttpException::class);
        $this->expectExceptionCode(400);
        (new Request('POST', '/', body: '{not json'))->json();
    }
}
