<?php

declare(strict_types=1);

namespace App\Service;

/**
 * Read-only catalog of held-out test buildings (data/catalog.csv).
 * The observed damage label is kept server-side: it is not returned by the
 * building endpoints and is only revealed when a prediction is verified.
 *
 * @phpstan-type Building array{id: string, longitude: float, latitude: float,
 *   features: array<string, float|null>, observed_damage: int, observed_damage_class: string}
 */
final class Catalog
{
    /** @var array<string, Building> */
    private array $buildings = [];

    /** @param list<string> $featureNames */
    public function __construct(string $csvPath, array $featureNames)
    {
        $fh = @fopen($csvPath, 'r');
        if ($fh === false) {
            throw new \RuntimeException('Cannot open catalog: ' . $csvPath);
        }
        try {
            $header = fgetcsv($fh, null, ',', '"', '');
            if (!is_array($header)) {
                throw new \RuntimeException('Catalog is empty.');
            }
            $header = array_map(static fn ($h): string => trim((string) $h), $header);
            $missing = array_diff(['IDs', 'Longitude', 'Latitude', 'Damage', 'Damage01', ...$featureNames], $header);
            if ($missing !== []) {
                throw new \RuntimeException('Catalog is missing columns: ' . implode(', ', $missing));
            }
            while (($row = fgetcsv($fh, null, ',', '"', '')) !== false) {
                if (count($row) !== count($header)) {
                    continue;
                }
                $r = array_combine($header, array_map(static fn ($v): string => trim((string) $v), $row));
                $id = self::normaliseId($r['IDs']);
                $features = [];
                foreach ($featureNames as $name) {
                    $features[$name] = $r[$name] === '' ? null : (float) $r[$name];
                }
                $this->buildings[$id] = [
                    'id' => $id,
                    'longitude' => (float) $r['Longitude'],
                    'latitude' => (float) $r['Latitude'],
                    'features' => $features,
                    'observed_damage' => (int) $r['Damage01'],
                    'observed_damage_class' => $r['Damage'],
                ];
            }
        } finally {
            fclose($fh);
        }
    }

    public static function normaliseId(string $id): string
    {
        $id = trim($id);

        return is_numeric($id) && (float) $id == (int) (float) $id ? (string) (int) (float) $id : $id;
    }

    public function count(): int
    {
        return count($this->buildings);
    }

    /** @return Building|null */
    public function find(string $id): ?array
    {
        return $this->buildings[self::normaliseId($id)] ?? null;
    }

    /**
     * Paginated, filtered list.
     *
     * Filters: search (ID substring), cbfr_min / cbfr_max (building flammability),
     * flat (1 = only flat terrain, Aspect = -1; 0 = only sloped).
     *
     * @param array<string, string> $query
     * @return array{items: list<Building>, total: int, page: int, per_page: int, pages: int}
     */
    public function search(array $query): array
    {
        $page = max(1, (int) ($query['page'] ?? 1));
        $perPage = min(100, max(1, (int) ($query['per_page'] ?? 20)));
        $search = trim($query['search'] ?? '');
        $cbfrMin = isset($query['cbfr_min']) && is_numeric($query['cbfr_min']) ? (float) $query['cbfr_min'] : null;
        $cbfrMax = isset($query['cbfr_max']) && is_numeric($query['cbfr_max']) ? (float) $query['cbfr_max'] : null;
        $flat = $query['flat'] ?? '';

        $matches = array_values(array_filter($this->buildings, static function (array $b) use ($search, $cbfrMin, $cbfrMax, $flat): bool {
            if ($search !== '' && !str_contains($b['id'], $search)) {
                return false;
            }
            $cbfr = $b['features']['CBFR'] ?? null;
            if ($cbfrMin !== null && ($cbfr === null || $cbfr < $cbfrMin)) {
                return false;
            }
            if ($cbfrMax !== null && ($cbfr === null || $cbfr > $cbfrMax)) {
                return false;
            }
            $isFlat = ($b['features']['Aspect'] ?? null) === -1.0;
            if ($flat === '1' && !$isFlat) {
                return false;
            }
            if ($flat === '0' && $isFlat) {
                return false;
            }

            return true;
        }));
        usort($matches, static fn (array $a, array $b): int => (int) $a['id'] <=> (int) $b['id'] ?: strcmp($a['id'], $b['id']));
        $total = count($matches);

        return [
            'items' => array_slice($matches, ($page - 1) * $perPage, $perPage),
            'total' => $total,
            'page' => $page,
            'per_page' => $perPage,
            'pages' => (int) max(1, ceil($total / $perPage)),
        ];
    }

    /**
     * Public view of a building (no observed label).
     *
     * @param Building $b
     * @return array{id: string, longitude: float, latitude: float, features: array<string, float|null>}
     */
    public static function publicView(array $b): array
    {
        return [
            'id' => $b['id'],
            'longitude' => $b['longitude'],
            'latitude' => $b['latitude'],
            'features' => $b['features'],
        ];
    }
}
