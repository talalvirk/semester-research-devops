<?php

declare(strict_types=1);

namespace App\Ml;

/** Raised when the ML service is unreachable or returns an error. */
final class MlServiceException extends \RuntimeException
{
    public function __construct(string $message, public readonly int $upstreamStatus = 0, public readonly mixed $detail = null)
    {
        parent::__construct($message);
    }
}
