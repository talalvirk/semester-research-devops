<?php

declare(strict_types=1);

namespace App\Tests\Support;

use App\Ml\MlClientInterface;
use App\Ml\MlServiceException;

/** Deterministic stand-in for the ML service, used by PHPUnit only. */
final class FakeMlClient implements MlClientInterface
{
    public bool $down = false;
    public float $probability = 0.8;
    /** @var list<array<string, float|null>> */
    public array $calls = [];

    public function health(): array
    {
        if ($this->down) {
            throw new MlServiceException('ML service is unreachable.');
        }

        return ['status' => 'ok', 'model_version' => '1.0.0-fake'];
    }

    public function modelInfo(): array
    {
        if ($this->down) {
            throw new MlServiceException('ML service is unreachable.');
        }

        return ['model_name' => 'fake', 'model_version' => '1.0.0-fake'];
    }

    public function predict(array $inputs, bool $explain = true): array
    {
        if ($this->down) {
            throw new MlServiceException('ML service is unreachable.');
        }
        $this->calls[] = $inputs;
        $cls = $this->probability >= 0.5 ? 1 : 0;

        return [
            'probability_damage' => $this->probability,
            'predicted_class' => $cls,
            'predicted_label' => $cls === 1 ? 'damage' : 'no damage',
            'threshold' => 0.5,
            'engineered_features' => ['Wind_U' => 1.0, 'Wind_V' => -2.0, 'Wind_Slope_Alignment' => null],
            'model_version' => '1.0.0-fake',
            'top_contributions' => [['feature' => 'CBFR', 'delta_vs_median' => 0.12]],
            'explanation_method' => 'fake',
        ];
    }
}
