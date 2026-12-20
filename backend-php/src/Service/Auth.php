<?php

declare(strict_types=1);

namespace App\Service;

use App\Http\HttpException;
use App\Http\Request;
use App\Repository\TokenRepository;
use App\Repository\UserRepository;

/** Resolves the authenticated user from the Bearer token. */
final class Auth
{
    public function __construct(
        private readonly UserRepository $users,
        private readonly TokenRepository $tokens,
    ) {
    }

    /** @return array{id: int, email: string, name: string, created_at: string} */
    public function requireUser(Request $request): array
    {
        $token = $request->bearerToken();
        if ($token === null) {
            throw new HttpException(401, 'Authentication required (Bearer token).');
        }
        $userId = $this->tokens->userIdForToken($token);
        $user = $userId === null ? null : $this->users->findById($userId);
        if ($user === null) {
            throw new HttpException(401, 'Invalid or expired token.');
        }

        return self::publicUser($user);
    }

    /**
     * @param array{id: int, email: string, name: string, created_at: string, password_hash?: string} $user
     * @return array{id: int, email: string, name: string, created_at: string}
     */
    public static function publicUser(array $user): array
    {
        return [
            'id' => $user['id'],
            'email' => $user['email'],
            'name' => $user['name'],
            'created_at' => $user['created_at'],
        ];
    }
}
