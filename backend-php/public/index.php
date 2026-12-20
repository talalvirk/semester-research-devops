<?php

declare(strict_types=1);

use App\App;
use App\Config;
use App\Http\Request;
use App\Http\Response;

require dirname(__DIR__) . '/vendor/autoload.php';

try {
    $app = App::fromConfig(Config::fromEnv());
    $app->handle(Request::fromGlobals())->send();
} catch (\Throwable $e) {
    error_log('[backend] bootstrap failure: ' . $e->getMessage());
    Response::json(['error' => 'Service unavailable.'], 503)->send();
}
