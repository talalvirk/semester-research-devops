<?php

declare(strict_types=1);

namespace App\Controller;

use App\Http\HttpException;
use App\Http\Request;
use App\Http\Response;
use App\Ml\MlClientInterface;
use App\Ml\MlServiceException;
use App\Service\Catalog;
use App\Service\FeatureSchema;
use PDO;

final class SystemController
{
    public function __construct(
        private readonly PDO $pdo,
        private readonly MlClientInterface $ml,
        private readonly Catalog $catalog,
        private readonly FeatureSchema $schema,
        private readonly string $appVersion,
    ) {
    }

    /** Liveness + dependency check. 200 only when the DB and the ML service are both up. */
    public function health(Request $request): Response
    {
        $db = ['status' => 'ok'];
        try {
            $this->pdo->query('SELECT 1');
        } catch (\Throwable $e) {
            $db = ['status' => 'error', 'error' => $e->getMessage()];
        }
        try {
            $mlHealth = $this->ml->health();
            $ml = ['status' => 'ok', 'model_version' => $mlHealth['model_version'] ?? null];
        } catch (MlServiceException $e) {
            $ml = ['status' => 'error', 'error' => $e->getMessage()];
        }
        $ok = $db['status'] === 'ok' && $ml['status'] === 'ok';

        return Response::json([
            'status' => $ok ? 'ok' : 'degraded',
            'service' => 'backend-php',
            'version' => $this->appVersion,
            'php' => PHP_VERSION,
            'checks' => [
                'database' => $db,
                'ml_service' => $ml,
                'catalog' => ['status' => 'ok', 'buildings' => $this->catalog->count()],
            ],
        ], $ok ? 200 : 503);
    }

    public function modelInfo(Request $request): Response
    {
        try {
            return Response::json($this->ml->modelInfo());
        } catch (MlServiceException $e) {
            throw new HttpException(502, $e->getMessage());
        }
    }

    public function schema(Request $request): Response
    {
        return Response::json(['features' => $this->schema->all()]);
    }
}
