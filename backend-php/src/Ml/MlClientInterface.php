<?php

declare(strict_types=1);

namespace App\Ml;

/** Contract for the internal ML inference service (replaced by a fake in tests). */
interface MlClientInterface
{
    /** @return array<string, mixed> decoded /health response */
    public function health(): array;

    /** @return array<string, mixed> decoded /model-info response */
    public function modelInfo(): array;

    /**
     * @param array<string, float|null> $inputs the 27 raw features
     * @return array<string, mixed> decoded /predict response
     */
    public function predict(array $inputs, bool $explain = true): array;
}
