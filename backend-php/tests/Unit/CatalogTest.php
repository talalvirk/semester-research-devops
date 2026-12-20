<?php

declare(strict_types=1);

namespace App\Tests\Unit;

use App\Service\Catalog;
use App\Service\FeatureSchema;
use PHPUnit\Framework\TestCase;

final class CatalogTest extends TestCase
{
    private Catalog $catalog;

    protected function setUp(): void
    {
        $root = dirname(__DIR__, 2);
        $schema = FeatureSchema::fromFile($root . '/config/feature_schema.json');
        $this->catalog = new Catalog($root . '/data/catalog.csv', $schema->names());
    }

    public function testLoadsAll300Buildings(): void
    {
        self::assertSame(300, $this->catalog->count());
    }

    public function testIdsAreNormalisedAndFindable(): void
    {
        self::assertSame('31', Catalog::normaliseId('31.0'));
        $b = $this->catalog->find('31.0');
        self::assertNotNull($b);
        self::assertSame('31', $b['id']);
        self::assertSame($b, $this->catalog->find('31'));
    }

    public function testPublicViewHidesObservedLabel(): void
    {
        $b = $this->catalog->find('31');
        self::assertNotNull($b);
        $view = Catalog::publicView($b);
        self::assertArrayNotHasKey('observed_damage', $view);
        self::assertCount(27, $view['features']);
    }

    public function testPaginationAndFilters(): void
    {
        $page = $this->catalog->search(['page' => '2', 'per_page' => '50']);
        self::assertSame(300, $page['total']);
        self::assertSame(6, $page['pages']);
        self::assertCount(50, $page['items']);

        $flat = $this->catalog->search(['flat' => '1', 'per_page' => '100']);
        foreach ($flat['items'] as $b) {
            self::assertSame(-1.0, $b['features']['Aspect']);
        }
        self::assertGreaterThan(0, $flat['total']);

        $cbfr = $this->catalog->search(['cbfr_min' => '5', 'per_page' => '100']);
        foreach ($cbfr['items'] as $b) {
            self::assertGreaterThanOrEqual(5.0, $b['features']['CBFR']);
        }
    }

    public function testEmptyPftk9IsNull(): void
    {
        $nulls = 0;
        foreach ($this->catalog->search(['per_page' => '100', 'page' => '1'])['items'] as $b) {
            $nulls += $b['features']['PFTk9'] === null ? 1 : 0;
        }
        foreach (['2', '3'] as $p) {
            foreach ($this->catalog->search(['per_page' => '100', 'page' => $p])['items'] as $b) {
                $nulls += $b['features']['PFTk9'] === null ? 1 : 0;
            }
        }
        self::assertSame(6, $nulls);
    }
}
