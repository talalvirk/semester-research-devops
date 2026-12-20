<?php

declare(strict_types=1);

namespace App\Service;

/**
 * The 27 raw model inputs (config/feature_schema.json) and their validation.
 * Bounds are the ranges observed in the training data; values outside them are
 * rejected because the model has no support there.
 *
 * @phpstan-type FeatureDef array{name: string, label: string, unit: string, group: string,
 *   min: float, max: float, default: float, nullable: bool, integer: bool}
 */
final class FeatureSchema
{
    /** @var list<FeatureDef> */
    private array $features;

    /** @param list<FeatureDef> $features */
    public function __construct(array $features)
    {
        if ($features === []) {
            throw new \InvalidArgumentException('Feature schema is empty.');
        }
        $this->features = $features;
    }

    public static function fromFile(string $path): self
    {
        $raw = @file_get_contents($path);
        if ($raw === false) {
            throw new \RuntimeException('Cannot read feature schema: ' . $path);
        }
        $data = json_decode($raw, true, 16, JSON_THROW_ON_ERROR);
        if (!is_array($data)) {
            throw new \RuntimeException('Feature schema must be a JSON array.');
        }
        $features = [];
        foreach ($data as $f) {
            if (!is_array($f) || !isset($f['name'], $f['min'], $f['max'])) {
                throw new \RuntimeException('Invalid feature definition in schema.');
            }
            $features[] = [
                'name' => (string) $f['name'],
                'label' => (string) ($f['label'] ?? $f['name']),
                'unit' => (string) ($f['unit'] ?? ''),
                'group' => (string) ($f['group'] ?? 'Other'),
                'min' => (float) $f['min'],
                'max' => (float) $f['max'],
                'default' => (float) ($f['default'] ?? $f['min']),
                'nullable' => (bool) ($f['nullable'] ?? false),
                'integer' => (bool) ($f['integer'] ?? false),
            ];
        }

        return new self($features);
    }

    /** @return list<FeatureDef> */
    public function all(): array
    {
        return $this->features;
    }

    /** @return list<string> */
    public function names(): array
    {
        return array_map(static fn (array $f): string => $f['name'], $this->features);
    }

    /**
     * Validate user-supplied inputs. Returns the cleaned values or a map of errors.
     *
     * @param array<mixed> $inputs
     * @return array{values: array<string, float|null>, errors: array<string, string>}
     */
    public function validate(array $inputs): array
    {
        $values = [];
        $errors = [];
        $known = array_flip($this->names());
        foreach (array_keys($inputs) as $key) {
            if (!isset($known[(string) $key])) {
                $errors[(string) $key] = 'Unknown feature.';
            }
        }
        foreach ($this->features as $f) {
            $name = $f['name'];
            if (!array_key_exists($name, $inputs)) {
                $errors[$name] = 'Required.';
                continue;
            }
            $v = $inputs[$name];
            if ($v === null || $v === '') {
                if ($f['nullable']) {
                    $values[$name] = null;
                } else {
                    $errors[$name] = 'Must not be empty.';
                }
                continue;
            }
            if (is_string($v) && is_numeric(trim($v))) {
                $v = (float) trim($v);
            }
            if (!is_int($v) && !is_float($v)) {
                $errors[$name] = 'Must be a number.';
                continue;
            }
            $v = (float) $v;
            if (!is_finite($v)) {
                $errors[$name] = 'Must be a finite number.';
                continue;
            }
            if ($v < $f['min'] || $v > $f['max']) {
                $errors[$name] = sprintf('Must be between %s and %s.', self::fmt($f['min']), self::fmt($f['max']));
                continue;
            }
            $values[$name] = $v;
        }

        return ['values' => $values, 'errors' => $errors];
    }

    private static function fmt(float $x): string
    {
        return rtrim(rtrim(sprintf('%.6F', $x), '0'), '.');
    }
}
