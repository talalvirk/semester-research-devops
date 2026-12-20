<?php

declare(strict_types=1);

namespace App\Controller;

use App\Http\HttpException;
use App\Http\Request;
use App\Http\Response;
use App\Repository\TokenRepository;
use App\Repository\UserRepository;
use App\Service\Auth;

final class AuthController
{
    public function __construct(
        private readonly UserRepository $users,
        private readonly TokenRepository $tokens,
        private readonly Auth $auth,
    ) {
    }

    public function register(Request $request): Response
    {
        $data = $request->json();
        $email = strtolower(trim(is_string($data['email'] ?? null) ? $data['email'] : ''));
        $password = is_string($data['password'] ?? null) ? $data['password'] : '';
        $name = trim(is_string($data['name'] ?? null) ? $data['name'] : '');

        $errors = [];
        if (filter_var($email, FILTER_VALIDATE_EMAIL) === false || strlen($email) > 254) {
            $errors['email'] = 'A valid email address is required.';
        }
        if (strlen($password) < 8 || strlen($password) > 200) {
            $errors['password'] = 'Password must be 8-200 characters.';
        }
        if ($name === '') {
            $name = explode('@', $email)[0];
        }
        if (mb_strlen($name) > 100) {
            $errors['name'] = 'Name must be at most 100 characters.';
        }
        if ($errors !== []) {
            throw new HttpException(422, 'Validation failed.', $errors);
        }
        if ($this->users->findByEmail($email) !== null) {
            throw new HttpException(409, 'An account with this email already exists.');
        }

        $id = $this->users->create($email, $name, password_hash($password, PASSWORD_DEFAULT));
        $user = $this->users->findById($id);
        if ($user === null) {
            throw new HttpException(500, 'User could not be created.');
        }

        return Response::json([
            'user' => Auth::publicUser($user),
            'token' => $this->tokens->issue($id),
            'token_type' => 'Bearer',
        ], 201);
    }

    public function login(Request $request): Response
    {
        $data = $request->json();
        $email = strtolower(trim(is_string($data['email'] ?? null) ? $data['email'] : ''));
        $password = is_string($data['password'] ?? null) ? $data['password'] : '';
        $user = $this->users->findByEmail($email);
        if ($user === null || !password_verify($password, $user['password_hash'])) {
            throw new HttpException(401, 'Invalid email or password.');
        }

        return Response::json([
            'user' => Auth::publicUser($user),
            'token' => $this->tokens->issue($user['id']),
            'token_type' => 'Bearer',
        ]);
    }

    public function me(Request $request): Response
    {
        return Response::json(['user' => $this->auth->requireUser($request)]);
    }
}
