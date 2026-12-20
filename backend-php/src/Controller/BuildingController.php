<?php

declare(strict_types=1);

namespace App\Controller;

use App\Http\HttpException;
use App\Http\Request;
use App\Http\Response;
use App\Service\Catalog;

final class BuildingController
{
    public function __construct(private readonly Catalog $catalog)
    {
    }

    public function index(Request $request): Response
    {
        $result = $this->catalog->search($request->query);
        $result['items'] = array_map([Catalog::class, 'publicView'], $result['items']);

        return Response::json($result);
    }

    public function show(Request $request): Response
    {
        $building = $this->catalog->find($request->param('id'));
        if ($building === null) {
            throw new HttpException(404, 'Building not found.');
        }

        return Response::json(Catalog::publicView($building));
    }
}
