<?php

declare(strict_types=1);

namespace App\Repository;

use App\Database;
use PDO;

/** Bearer tokens. Only a SHA-256 hash of each token is stored. */
final class TokenRepository
{
    public function __construct(private readonly PDO $pdo, private readonly int $ttlSeconds)
    {
    }

    /** Issue a new token for the user and return the plain token (shown once). */
    public function issue(int $userId): string
    {
        $token = bin2hex(random_bytes(32));
        $stmt = $this->pdo->prepare(
            'INSERT INTO api_tokens (user_id, token_hash, expires_at, created_at) VALUES (:u, :h, :e, :now)',
        );
        $stmt->execute([
            'u' => $userId,
            'h' => hash('sha256', $token),
            'e' => time() + $this->ttlSeconds,
            'now' => Database::now(),
        ]);

        return $token;
    }

    public function userIdForToken(string $token): ?int
    {
        $stmt = $this->pdo->prepare('SELECT user_id FROM api_tokens WHERE token_hash = :h AND expires_at > :t');
        $stmt->execute(['h' => hash('sha256', $token), 't' => time()]);
        $id = $stmt->fetchColumn();

        return $id === false ? null : (int) $id;
    }
}
