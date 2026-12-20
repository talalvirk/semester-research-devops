<?php

declare(strict_types=1);

namespace App;

use App\Controller\AuthController;
use App\Controller\BuildingController;
use App\Controller\PredictionController;
use App\Controller\SystemController;
use App\Http\HttpException;
use App\Http\Request;
use App\Http\Response;
use App\Http\Router;
use App\Ml\HttpMlClient;
use App\Ml\MlClientInterface;
use App\Repository\PredictionRepository;
use App\Repository\TokenRepository;
use App\Repository\UserRepository;
use App\Service\Auth;
use App\Service\Catalog;
use App\Service\FeatureSchema;
use PDO;

/** Composition root: wires dependencies, routes, CORS and error handling. */
final class App
{
    private Router $router;

    /** @param list<string> $corsAllowedOrigins */
    public function __construct(
        PDO $pdo,
        MlClientInterface $ml,
        Catalog $catalog,
        FeatureSchema $schema,
        private readonly array $corsAllowedOrigins,
        int $tokenTtlSeconds = 604800,
        string $appVersion = '1.0.0',
    ) {
        $users = new UserRepository($pdo);
        $tokens = new TokenRepository($pdo, $tokenTtlSeconds);
        $predictions = new PredictionRepository($pdo);
        $auth = new Auth($users, $tokens);

        $authC = new AuthController($users, $tokens, $auth);
        $systemC = new SystemController($pdo, $ml, $catalog, $schema, $appVersion);
        $buildingC = new BuildingController($catalog);
        $predictionC = new PredictionController($auth, $predictions, $catalog, $schema, $ml);

        $r = new Router();
        $r->add('GET', '/api/health', $systemC->health(...));
        $r->add('GET', '/api/model-info', $systemC->modelInfo(...));
        $r->add('GET', '/api/feature-schema', $systemC->schema(...));
        $r->add('POST', '/api/auth/register', $authC->register(...));
        $r->add('POST', '/api/auth/login', $authC->login(...));
        $r->add('GET', '/api/auth/me', $authC->me(...));
        $r->add('GET', '/api/buildings', $buildingC->index(...));
        $r->add('GET', '/api/buildings/{id}', $buildingC->show(...));
        $r->add('POST', '/api/predictions', $predictionC->create(...));
        $r->add('GET', '/api/predictions', $predictionC->index(...));
        $r->add('GET', '/api/predictions/{id}', $predictionC->show(...));
        $r->add('POST', '/api/predictions/{id}/verify', $predictionC->verify(...));
        $r->add('GET', '/api/stats', $predictionC->stats(...));
        $this->router = $r;
    }

    public static function fromConfig(Config $config): self
    {
        $schema = FeatureSchema::fromFile($config->schemaPath);

        return new self(
            Database::connect($config->dbPath),
            new HttpMlClient($config->mlServiceUrl, $config->mlServiceToken, $config->mlTimeoutSeconds),
            new Catalog($config->catalogPath, $schema->names()),
            $schema,
            $config->corsAllowedOrigins,
            $config->tokenTtlSeconds,
            $config->appVersion,
        );
    }

    public function handle(Request $request): Response
    {
        $cors = $this->corsHeaders($request);
        if ($request->method === 'OPTIONS') {
            return Response::noContent()->withHeaders($cors);
        }
        try {
            $response = $this->router->dispatch($request);
        } catch (HttpException $e) {
            $body = ['error' => $e->getMessage()];
            if ($e->details !== []) {
                $body['details'] = $e->details;
            }
            $response = Response::json($body, $e->status);
        } catch (\Throwable $e) {
            error_log('[backend] ' . $e::class . ': ' . $e->getMessage());
            $response = Response::json(['error' => 'Internal server error.'], 500);
        }

        return $response->withHeaders($cors);
    }

    /** @return array<string, string> */
    private function corsHeaders(Request $request): array
    {
        $origin = $request->header('origin');
        if ($origin === null) {
            return [];
        }
        $allowed = in_array('*', $this->corsAllowedOrigins, true) || in_array($origin, $this->corsAllowedOrigins, true);
        if (!$allowed) {
            return ['Vary' => 'Origin'];
        }

        return [
            'Access-Control-Allow-Origin' => $origin,
            'Access-Control-Allow-Methods' => 'GET, POST, OPTIONS',
            'Access-Control-Allow-Headers' => 'Authorization, Content-Type',
            'Access-Control-Max-Age' => '600',
            'Vary' => 'Origin',
        ];
    }
}
