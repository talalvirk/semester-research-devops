<?php

declare(strict_types=1);

namespace App\Repository;

use App\Database;
use PDO;

/**
 * @phpstan-type PredictionRow array{
 *   id: int, user_id: int, building_id: string|null, source: string,
 *   inputs: array<string, float|null>, result: array<string, mixed>,
 *   probability_damage: float, predicted_class: int, model_version: string,
 *   observed_damage: int|null, is_correct: bool|null, verified_at: string|null, created_at: string
 * }
 */
final class PredictionRepository
{
    public function __construct(private readonly PDO $pdo)
    {
    }

    /**
     * @param array<string, float|null> $inputs
     * @param array<string, mixed> $result
     */
    public function create(int $userId, ?string $buildingId, array $inputs, array $result): int
    {
        $stmt = $this->pdo->prepare(<<<'SQL'
            INSERT INTO predictions (user_id, building_id, source, inputs_json, result_json,
                probability_damage, predicted_class, model_version, created_at)
            VALUES (:u, :b, :s, :i, :r, :p, :c, :v, :now)
            SQL);
        $stmt->execute([
            'u' => $userId,
            'b' => $buildingId,
            's' => $buildingId === null ? 'manual' : 'catalog',
            'i' => json_encode($inputs, JSON_THROW_ON_ERROR | JSON_PRESERVE_ZERO_FRACTION),
            'r' => json_encode($result, JSON_THROW_ON_ERROR | JSON_PRESERVE_ZERO_FRACTION),
            'p' => (float) ($result['probability_damage'] ?? 0.0),
            'c' => (int) ($result['predicted_class'] ?? 0),
            'v' => (string) ($result['model_version'] ?? 'unknown'),
            'now' => Database::now(),
        ]);

        return (int) $this->pdo->lastInsertId();
    }

    /** @return PredictionRow|null */
    public function findForUser(int $id, int $userId): ?array
    {
        $stmt = $this->pdo->prepare('SELECT * FROM predictions WHERE id = :id AND user_id = :u');
        $stmt->execute(['id' => $id, 'u' => $userId]);
        $row = $stmt->fetch();

        return is_array($row) ? $this->hydrate($row) : null;
    }

    /** @return array{items: list<PredictionRow>, total: int} */
    public function listForUser(int $userId, int $limit, int $offset): array
    {
        $stmt = $this->pdo->prepare(
            'SELECT * FROM predictions WHERE user_id = :u ORDER BY id DESC LIMIT :l OFFSET :o',
        );
        $stmt->bindValue('u', $userId, PDO::PARAM_INT);
        $stmt->bindValue('l', $limit, PDO::PARAM_INT);
        $stmt->bindValue('o', $offset, PDO::PARAM_INT);
        $stmt->execute();
        $items = [];
        foreach ($stmt->fetchAll() as $row) {
            if (is_array($row)) {
                $items[] = $this->hydrate($row);
            }
        }
        $count = $this->pdo->prepare('SELECT COUNT(*) FROM predictions WHERE user_id = :u');
        $count->execute(['u' => $userId]);

        return ['items' => $items, 'total' => (int) $count->fetchColumn()];
    }

    public function verify(int $id, int $observed, bool $correct): void
    {
        $stmt = $this->pdo->prepare(
            'UPDATE predictions SET observed_damage = :o, is_correct = :c, verified_at = :now WHERE id = :id',
        );
        $stmt->execute(['o' => $observed, 'c' => $correct ? 1 : 0, 'now' => Database::now(), 'id' => $id]);
    }

    /**
     * Verification statistics. When $userId is null, statistics cover all users.
     *
     * @return array{total: int, verified: int, correct: int, true_positive: int, true_negative: int,
     *   false_positive: int, false_negative: int, by_source: array<string, array{verified: int, correct: int}>}
     */
    public function stats(?int $userId): array
    {
        $where = $userId === null ? '' : 'WHERE user_id = :u';
        $stmt = $this->pdo->prepare(<<<SQL
            SELECT source,
                COUNT(*) AS total,
                SUM(CASE WHEN observed_damage IS NOT NULL THEN 1 ELSE 0 END) AS verified,
                SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) AS correct,
                SUM(CASE WHEN predicted_class = 1 AND observed_damage = 1 THEN 1 ELSE 0 END) AS tp,
                SUM(CASE WHEN predicted_class = 0 AND observed_damage = 0 THEN 1 ELSE 0 END) AS tn,
                SUM(CASE WHEN predicted_class = 1 AND observed_damage = 0 THEN 1 ELSE 0 END) AS fp,
                SUM(CASE WHEN predicted_class = 0 AND observed_damage = 1 THEN 1 ELSE 0 END) AS fn
            FROM predictions {$where} GROUP BY source
            SQL);
        $stmt->execute($userId === null ? [] : ['u' => $userId]);
        $out = [
            'total' => 0, 'verified' => 0, 'correct' => 0,
            'true_positive' => 0, 'true_negative' => 0, 'false_positive' => 0, 'false_negative' => 0,
            'by_source' => [],
        ];
        foreach ($stmt->fetchAll() as $row) {
            if (!is_array($row)) {
                continue;
            }
            $out['total'] += (int) $row['total'];
            $out['verified'] += (int) $row['verified'];
            $out['correct'] += (int) $row['correct'];
            $out['true_positive'] += (int) $row['tp'];
            $out['true_negative'] += (int) $row['tn'];
            $out['false_positive'] += (int) $row['fp'];
            $out['false_negative'] += (int) $row['fn'];
            $out['by_source'][(string) $row['source']] = [
                'verified' => (int) $row['verified'],
                'correct' => (int) $row['correct'],
            ];
        }

        return $out;
    }

    /**
     * @param array<mixed> $row
     * @return PredictionRow
     */
    private function hydrate(array $row): array
    {
        /** @var array<string, float|null> $inputs */
        $inputs = json_decode((string) $row['inputs_json'], true) ?: [];
        /** @var array<string, mixed> $result */
        $result = json_decode((string) $row['result_json'], true) ?: [];

        return [
            'id' => (int) $row['id'],
            'user_id' => (int) $row['user_id'],
            'building_id' => $row['building_id'] === null ? null : (string) $row['building_id'],
            'source' => (string) $row['source'],
            'inputs' => $inputs,
            'result' => $result,
            'probability_damage' => (float) $row['probability_damage'],
            'predicted_class' => (int) $row['predicted_class'],
            'model_version' => (string) $row['model_version'],
            'observed_damage' => $row['observed_damage'] === null ? null : (int) $row['observed_damage'],
            'is_correct' => $row['is_correct'] === null ? null : (bool) $row['is_correct'],
            'verified_at' => $row['verified_at'] === null ? null : (string) $row['verified_at'],
            'created_at' => (string) $row['created_at'],
        ];
    }
}
