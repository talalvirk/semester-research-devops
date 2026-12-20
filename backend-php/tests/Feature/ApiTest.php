<?php

declare(strict_types=1);

namespace App\Tests\Feature;

use App\App;
use App\Database;
use App\Http\Request;
use App\Http\Response;
use App\Service\Catalog;
use App\Service\FeatureSchema;
use App\Tests\Support\FakeMlClient;
use PHPUnit\Framework\TestCase;

/** Full HTTP-level tests of the API with in-memory SQLite and a fake ML client. */
final class ApiTest extends TestCase
{
    private App $app;
    private FakeMlClient $ml;
    private Catalog $catalog;
    private FeatureSchema $schema;

    protected function setUp(): void
    {
        $root = dirname(__DIR__, 2);
        $this->schema = FeatureSchema::fromFile($root . '/config/feature_schema.json');
        $this->catalog = new Catalog($root . '/data/catalog.csv', $this->schema->names());
        $this->ml = new FakeMlClient();
        $this->app = new App(
            Database::connect(':memory:'),
            $this->ml,
            $this->catalog,
            $this->schema,
            ['http://localhost'],
        );
    }

    /**
     * @param array<mixed>|null $body
     * @param array<string, string> $query
     */
    private function call(string $method, string $path, ?array $body = null, ?string $token = null, array $query = [], ?string $origin = null): Response
    {
        $headers = ['content-type' => 'application/json'];
        if ($token !== null) {
            $headers['authorization'] = 'Bearer ' . $token;
        }
        if ($origin !== null) {
            $headers['origin'] = $origin;
        }

        return $this->app->handle(new Request(
            $method,
            $path,
            $query,
            $headers,
            $body === null ? '' : (string) json_encode($body),
        ));
    }

    private function registerToken(string $email = 'analyst@example.com'): string
    {
        $res = $this->call('POST', '/api/auth/register', ['email' => $email, 'password' => 'correct-horse', 'name' => 'Analyst']);
        self::assertSame(201, $res->status, $res->body);
        $token = $res->data()['token'] ?? null;
        self::assertIsString($token);

        return $token;
    }

    /** @return array<string, float|null> */
    private function defaultInputs(): array
    {
        $out = [];
        foreach ($this->schema->all() as $f) {
            $out[$f['name']] = $f['default'];
        }

        return $out;
    }

    private function catalogBuildingWithLabel(int $label): string
    {
        foreach ([1, 2, 3] as $page) {
            foreach ($this->catalog->search(['per_page' => '100', 'page' => (string) $page])['items'] as $b) {
                if ($b['observed_damage'] === $label) {
                    return $b['id'];
                }
            }
        }
        self::fail('no building with label ' . $label);
    }

    public function testHealthOkAndDegraded(): void
    {
        $res = $this->call('GET', '/api/health');
        self::assertSame(200, $res->status);
        self::assertSame('ok', $res->data()['status']);
        self::assertSame(300, $res->data()['checks']['catalog']['buildings']);

        $this->ml->down = true;
        $res = $this->call('GET', '/api/health');
        self::assertSame(503, $res->status);
        self::assertSame('error', $res->data()['checks']['ml_service']['status']);
    }

    public function testRegisterLoginMe(): void
    {
        $token = $this->registerToken();
        self::assertSame(409, $this->call('POST', '/api/auth/register', ['email' => 'analyst@example.com', 'password' => 'another-pass'])->status);
        self::assertSame(422, $this->call('POST', '/api/auth/register', ['email' => 'bad', 'password' => 'x'])->status);

        self::assertSame(401, $this->call('POST', '/api/auth/login', ['email' => 'analyst@example.com', 'password' => 'wrong-pass'])->status);
        $login = $this->call('POST', '/api/auth/login', ['email' => 'ANALYST@example.com', 'password' => 'correct-horse']);
        self::assertSame(200, $login->status);
        self::assertNotSame($token, $login->data()['token']);

        $me = $this->call('GET', '/api/auth/me', null, $token);
        self::assertSame('analyst@example.com', $me->data()['user']['email']);
        self::assertArrayNotHasKey('password_hash', $me->data()['user']);
        self::assertSame(401, $this->call('GET', '/api/auth/me')->status);
        self::assertSame(401, $this->call('GET', '/api/auth/me', null, 'not-a-token')->status);
    }

    public function testBuildingsListAndDetailHideLabels(): void
    {
        $list = $this->call('GET', '/api/buildings', query: ['per_page' => '10']);
        self::assertSame(200, $list->status);
        self::assertSame(300, $list->data()['total']);
        self::assertCount(10, $list->data()['items']);
        self::assertArrayNotHasKey('observed_damage', $list->data()['items'][0]);

        $detail = $this->call('GET', '/api/buildings/31');
        self::assertSame(200, $detail->status);
        self::assertSame('31', $detail->data()['id']);
        self::assertSame(404, $this->call('GET', '/api/buildings/999999999')->status);
    }

    public function testPredictionRequiresAuth(): void
    {
        self::assertSame(401, $this->call('POST', '/api/predictions', ['building_id' => '31'])->status);
    }

    public function testCatalogPredictionAndAutomaticVerification(): void
    {
        $token = $this->registerToken();
        $damagedId = $this->catalogBuildingWithLabel(1);

        $this->ml->probability = 0.9;
        $res = $this->call('POST', '/api/predictions', ['building_id' => $damagedId], $token);
        self::assertSame(201, $res->status, $res->body);
        $p = $res->data();
        self::assertSame('catalog', $p['source']);
        self::assertSame(1, $p['predicted_class']);
        self::assertArrayHasKey('Wind_U', $p['engineered_features']);
        self::assertNotEmpty($p['top_contributions']);
        self::assertStringContainsString('not emergency guidance', $p['disclaimer']);
        self::assertFalse($p['verification']['verified']);
        self::assertCount(27, $this->ml->calls[0]);

        $v = $this->call('POST', '/api/predictions/' . $p['id'] . '/verify', [], $token);
        self::assertSame(200, $v->status, $v->body);
        self::assertTrue($v->data()['verification']['verified']);
        self::assertSame(1, $v->data()['verification']['observed_damage']);
        self::assertTrue($v->data()['verification']['is_correct']);

        // A contradicting manual label for a catalog building is refused.
        self::assertSame(422, $this->call('POST', '/api/predictions/' . $p['id'] . '/verify', ['observed_damage' => 0], $token)->status);
    }

    public function testManualPredictionValidationAndVerification(): void
    {
        $token = $this->registerToken();

        $bad = $this->defaultInputs();
        $bad['WD'] = 999.0;
        $res = $this->call('POST', '/api/predictions', ['inputs' => $bad], $token);
        self::assertSame(422, $res->status);
        self::assertArrayHasKey('WD', $res->data()['details']);
        self::assertSame([], $this->ml->calls, 'invalid input must not reach the ML service');

        self::assertSame(422, $this->call('POST', '/api/predictions', ['inputs' => $this->defaultInputs(), 'building_id' => '31'], $token)->status);

        $this->ml->probability = 0.2;
        $res = $this->call('POST', '/api/predictions', ['inputs' => $this->defaultInputs()], $token);
        self::assertSame(201, $res->status, $res->body);
        $id = $res->data()['id'];
        self::assertSame('manual', $res->data()['source']);

        self::assertSame(422, $this->call('POST', "/api/predictions/{$id}/verify", [], $token)->status);
        $v = $this->call('POST', "/api/predictions/{$id}/verify", ['observed_damage' => 1], $token);
        self::assertSame(200, $v->status);
        self::assertFalse($v->data()['verification']['is_correct']);
    }

    public function testHistoryIsPerUserAndStatsComputeAccuracy(): void
    {
        $alice = $this->registerToken('alice@example.com');
        $bob = $this->registerToken('bob@example.com');

        $this->ml->probability = 0.9;
        $p1 = $this->call('POST', '/api/predictions', ['building_id' => $this->catalogBuildingWithLabel(1)], $alice)->data();
        $p2 = $this->call('POST', '/api/predictions', ['building_id' => $this->catalogBuildingWithLabel(0)], $alice)->data();
        $this->call('POST', "/api/predictions/{$p1['id']}/verify", [], $alice);
        $this->call('POST', "/api/predictions/{$p2['id']}/verify", [], $alice);

        $hist = $this->call('GET', '/api/predictions', null, $alice);
        self::assertSame(2, $hist->data()['total']);
        self::assertSame($p2['id'], $hist->data()['items'][0]['id'], 'newest first');

        self::assertSame(0, $this->call('GET', '/api/predictions', null, $bob)->data()['total']);
        self::assertSame(404, $this->call('GET', "/api/predictions/{$p1['id']}", null, $bob)->status);
        self::assertSame(200, $this->call('GET', "/api/predictions/{$p1['id']}", null, $alice)->status);

        $stats = $this->call('GET', '/api/stats', null, $alice)->data();
        self::assertSame(2, $stats['user']['verified']);
        self::assertSame(1, $stats['user']['correct']);
        self::assertSame(0.5, $stats['user']['accuracy']);
        self::assertSame(1, $stats['user']['true_positive']);
        self::assertSame(1, $stats['user']['false_positive']);
        self::assertNull($this->call('GET', '/api/stats', null, $bob)->data()['user']['accuracy']);
    }

    public function testMlOutageReturns502(): void
    {
        $token = $this->registerToken();
        $this->ml->down = true;
        self::assertSame(502, $this->call('POST', '/api/predictions', ['building_id' => '31'], $token)->status);
        self::assertSame(502, $this->call('GET', '/api/model-info')->status);
    }

    public function testCorsAllowedAndDisallowedOrigins(): void
    {
        $pre = $this->call('OPTIONS', '/api/predictions', origin: 'http://localhost');
        self::assertSame(204, $pre->status);
        self::assertSame('http://localhost', $pre->headers['Access-Control-Allow-Origin']);
        self::assertStringContainsString('Authorization', $pre->headers['Access-Control-Allow-Headers']);

        $other = $this->call('GET', '/api/health', origin: 'http://evil.example');
        self::assertArrayNotHasKey('Access-Control-Allow-Origin', $other->headers);
    }

    public function testUnknownRouteAndBadJson(): void
    {
        self::assertSame(404, $this->call('GET', '/api/nope')->status);
        self::assertSame(405, $this->call('DELETE', '/api/buildings')->status);
        $res = $this->app->handle(new Request('POST', '/api/auth/login', body: '{oops'));
        self::assertSame(400, $res->status);
    }
}
