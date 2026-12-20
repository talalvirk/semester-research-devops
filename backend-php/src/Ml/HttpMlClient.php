<?php

declare(strict_types=1);

namespace App\Ml;

/** Calls the FastAPI ML service over the private Docker network. */
final class HttpMlClient implements MlClientInterface
{
    public function __construct(
        private readonly string $baseUrl,
        private readonly string $token = '',
        private readonly float $timeoutSeconds = 15.0,
    ) {
    }

    public function health(): array
    {
        return $this->request('GET', '/health');
    }

    public function modelInfo(): array
    {
        return $this->request('GET', '/model-info');
    }

    public function predict(array $inputs, bool $explain = true): array
    {
        return $this->request('POST', '/predict', ['inputs' => (object) $inputs, 'explain' => $explain]);
    }

    /**
     * @param array<string, mixed>|null $body
     * @return array<string, mixed>
     */
    private function request(string $method, string $path, ?array $body = null): array
    {
        $headers = ['Accept: application/json'];
        if ($this->token !== '') {
            $headers[] = 'X-Internal-Token: ' . $this->token;
        }
        $content = '';
        if ($body !== null) {
            $headers[] = 'Content-Type: application/json';
            $content = json_encode($body, JSON_THROW_ON_ERROR | JSON_PRESERVE_ZERO_FRACTION);
        }
        $context = stream_context_create(['http' => [
            'method' => $method,
            'header' => implode("\r\n", $headers),
            'content' => $content,
            'timeout' => $this->timeoutSeconds,
            'ignore_errors' => true,
        ]]);

        $http_response_header = [];
        $raw = @file_get_contents($this->baseUrl . $path, false, $context);
        if ($raw === false) {
            throw new MlServiceException('ML service is unreachable at ' . $this->baseUrl . '.');
        }
        $status = 0;
        foreach ($http_response_header as $line) {
            if (preg_match('#^HTTP/\S+\s+(\d{3})#', $line, $m)) {
                $status = (int) $m[1];
            }
        }
        $data = json_decode($raw, true);
        if ($status < 200 || $status >= 300) {
            $detail = is_array($data) ? ($data['detail'] ?? $data) : $raw;
            throw new MlServiceException('ML service returned HTTP ' . $status . '.', $status, $detail);
        }
        if (!is_array($data)) {
            throw new MlServiceException('ML service returned invalid JSON.', $status);
        }

        /** @var array<string, mixed> $data */
        return $data;
    }
}
