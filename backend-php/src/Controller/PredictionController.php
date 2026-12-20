<?php

declare(strict_types=1);

namespace App\Controller;

use App\Http\HttpException;
use App\Http\Request;
use App\Http\Response;
use App\Ml\MlClientInterface;
use App\Ml\MlServiceException;
use App\Repository\PredictionRepository;
use App\Service\Auth;
use App\Service\Catalog;
use App\Service\FeatureSchema;

final class PredictionController
{
    public const DISCLAIMER = 'Research estimate from a Random Forest model trained on historical CAL FIRE '
        . 'damage inspections (2013-2024). It is not a forecast and not emergency guidance.';

    public function __construct(
        private readonly Auth $auth,
        private readonly PredictionRepository $predictions,
        private readonly Catalog $catalog,
        private readonly FeatureSchema $schema,
        private readonly MlClientInterface $ml,
    ) {
    }

    /** POST /api/predictions with {"building_id": "..."} or {"inputs": {...}}. */
    public function create(Request $request): Response
    {
        $user = $this->auth->requireUser($request);
        $data = $request->json();
        $hasBuilding = isset($data['building_id']) && $data['building_id'] !== '';
        $hasInputs = isset($data['inputs']);
        if ($hasBuilding === $hasInputs) {
            throw new HttpException(422, 'Send exactly one of "building_id" or "inputs".');
        }

        $buildingId = null;
        if ($hasBuilding) {
            if (!is_scalar($data['building_id'])) {
                throw new HttpException(422, '"building_id" must be a string or number.');
            }
            $building = $this->catalog->find((string) $data['building_id']);
            if ($building === null) {
                throw new HttpException(404, 'Building not found.');
            }
            $buildingId = $building['id'];
            $raw = $building['features'];
        } else {
            if (!is_array($data['inputs'])) {
                throw new HttpException(422, '"inputs" must be an object of feature values.');
            }
            $raw = $data['inputs'];
        }

        $validated = $this->schema->validate($raw);
        if ($validated['errors'] !== []) {
            throw new HttpException(422, 'Invalid feature inputs.', $validated['errors']);
        }

        try {
            $result = $this->ml->predict($validated['values']);
        } catch (MlServiceException $e) {
            $status = $e->upstreamStatus === 422 ? 422 : 502;
            throw new HttpException($status, $e->getMessage(), is_array($e->detail) ? $e->detail : ['detail' => $e->detail]);
        }
        if (!isset($result['probability_damage'], $result['predicted_class'])) {
            throw new HttpException(502, 'ML service response is missing prediction fields.');
        }

        $id = $this->predictions->create($user['id'], $buildingId, $validated['values'], $result);
        $row = $this->predictions->findForUser($id, $user['id']);
        if ($row === null) {
            throw new HttpException(500, 'Prediction could not be stored.');
        }

        return Response::json($this->view($row), 201);
    }

    public function index(Request $request): Response
    {
        $user = $this->auth->requireUser($request);
        $page = max(1, (int) ($request->query['page'] ?? 1));
        $perPage = min(100, max(1, (int) ($request->query['per_page'] ?? 20)));
        $list = $this->predictions->listForUser($user['id'], $perPage, ($page - 1) * $perPage);

        return Response::json([
            'items' => array_map(fn (array $r): array => $this->view($r, false), $list['items']),
            'total' => $list['total'],
            'page' => $page,
            'per_page' => $perPage,
            'pages' => (int) max(1, ceil($list['total'] / $perPage)),
        ]);
    }

    public function show(Request $request): Response
    {
        $user = $this->auth->requireUser($request);

        return Response::json($this->view($this->findOwned($request, $user['id'])));
    }

    /**
     * POST /api/predictions/{id}/verify.
     * Catalog predictions are checked against the held-out label automatically;
     * manual predictions need {"observed_damage": 0|1}.
     */
    public function verify(Request $request): Response
    {
        $user = $this->auth->requireUser($request);
        $row = $this->findOwned($request, $user['id']);
        $data = $request->json();

        if ($row['building_id'] !== null) {
            $building = $this->catalog->find($row['building_id']);
            if ($building === null) {
                throw new HttpException(409, 'Catalog building no longer exists.');
            }
            $observed = $building['observed_damage'];
            if (isset($data['observed_damage']) && (int) $data['observed_damage'] !== $observed) {
                throw new HttpException(422, 'observed_damage contradicts the recorded label for this catalog building.');
            }
        } else {
            $value = $data['observed_damage'] ?? null;
            if (!in_array($value, [0, 1, '0', '1'], true)) {
                throw new HttpException(422, 'observed_damage must be 0 (no damage) or 1 (damage).');
            }
            $observed = (int) $value;
        }

        $this->predictions->verify($row['id'], $observed, $observed === $row['predicted_class']);
        $updated = $this->predictions->findForUser($row['id'], $user['id']);
        if ($updated === null) {
            throw new HttpException(500, 'Prediction disappeared.');
        }

        return Response::json($this->view($updated));
    }

    public function stats(Request $request): Response
    {
        $user = $this->auth->requireUser($request);

        return Response::json([
            'user' => self::withAccuracy($this->predictions->stats($user['id'])),
            'global' => self::withAccuracy($this->predictions->stats(null)),
        ]);
    }

    /**
     * @param array{total: int, verified: int, correct: int} $s
     * @return array<string, mixed>
     */
    private static function withAccuracy(array $s): array
    {
        $s['accuracy'] = $s['verified'] > 0 ? round($s['correct'] / $s['verified'], 4) : null;

        return $s;
    }

    /**
     * @return array{id: int, user_id: int, building_id: string|null, source: string,
     *   inputs: array<string, float|null>, result: array<string, mixed>, probability_damage: float,
     *   predicted_class: int, model_version: string, observed_damage: int|null, is_correct: bool|null,
     *   verified_at: string|null, created_at: string}
     */
    private function findOwned(Request $request, int $userId): array
    {
        $id = $request->param('id');
        if (!ctype_digit($id)) {
            throw new HttpException(404, 'Prediction not found.');
        }
        $row = $this->predictions->findForUser((int) $id, $userId);
        if ($row === null) {
            throw new HttpException(404, 'Prediction not found.');
        }

        return $row;
    }

    /**
     * @param array{id: int, building_id: string|null, source: string, inputs: array<string, float|null>,
     *   result: array<string, mixed>, probability_damage: float, predicted_class: int, model_version: string,
     *   observed_damage: int|null, is_correct: bool|null, verified_at: string|null, created_at: string} $row
     * @return array<string, mixed>
     */
    private function view(array $row, bool $full = true): array
    {
        $result = $row['result'];
        $out = [
            'id' => $row['id'],
            'source' => $row['source'],
            'building_id' => $row['building_id'],
            'probability_damage' => $row['probability_damage'],
            'predicted_class' => $row['predicted_class'],
            'predicted_label' => $result['predicted_label'] ?? ($row['predicted_class'] === 1 ? 'damage' : 'no damage'),
            'model_version' => $row['model_version'],
            'verification' => [
                'verified' => $row['observed_damage'] !== null,
                'observed_damage' => $row['observed_damage'],
                'is_correct' => $row['is_correct'],
                'verified_at' => $row['verified_at'],
            ],
            'created_at' => $row['created_at'],
        ];
        if ($full) {
            $out['threshold'] = $result['threshold'] ?? null;
            $out['engineered_features'] = $result['engineered_features'] ?? null;
            $out['top_contributions'] = $result['top_contributions'] ?? [];
            $out['explanation_method'] = $result['explanation_method'] ?? null;
            $out['inputs'] = $row['inputs'];
            $out['disclaimer'] = self::DISCLAIMER;
            if ($row['observed_damage'] !== null && $row['building_id'] !== null) {
                $b = $this->catalog->find($row['building_id']);
                $out['verification']['observed_damage_class'] = $b['observed_damage_class'] ?? null;
            }
        }

        return $out;
    }
}
