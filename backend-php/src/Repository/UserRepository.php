<?php

declare(strict_types=1);

namespace App\Repository;

use App\Database;
use PDO;

/**
 * @phpstan-type UserRow array{id: int, email: string, name: string, password_hash: string, created_at: string}
 */
final class UserRepository
{
    public function __construct(private readonly PDO $pdo)
    {
    }

    /** @return UserRow|null */
    public function findByEmail(string $email): ?array
    {
        $stmt = $this->pdo->prepare('SELECT * FROM users WHERE email = :email');
        $stmt->execute(['email' => strtolower($email)]);

        return $this->hydrate($stmt->fetch());
    }

    /** @return UserRow|null */
    public function findById(int $id): ?array
    {
        $stmt = $this->pdo->prepare('SELECT * FROM users WHERE id = :id');
        $stmt->execute(['id' => $id]);

        return $this->hydrate($stmt->fetch());
    }

    public function create(string $email, string $name, string $passwordHash): int
    {
        $stmt = $this->pdo->prepare(
            'INSERT INTO users (email, name, password_hash, created_at) VALUES (:email, :name, :hash, :now)',
        );
        $stmt->execute([
            'email' => strtolower($email),
            'name' => $name,
            'hash' => $passwordHash,
            'now' => Database::now(),
        ]);

        return (int) $this->pdo->lastInsertId();
    }

    /** @return UserRow|null */
    private function hydrate(mixed $row): ?array
    {
        if (!is_array($row)) {
            return null;
        }

        return [
            'id' => (int) $row['id'],
            'email' => (string) $row['email'],
            'name' => (string) $row['name'],
            'password_hash' => (string) $row['password_hash'],
            'created_at' => (string) $row['created_at'],
        ];
    }
}
