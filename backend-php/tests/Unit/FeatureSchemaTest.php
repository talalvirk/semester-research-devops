<?php

declare(strict_types=1);

namespace App\Tests\Unit;

use App\Service\FeatureSchema;
use PHPUnit\Framework\TestCase;

final class FeatureSchemaTest extends TestCase
{
    private FeatureSchema $schema;

    protected function setUp(): void
    {
        $this->schema = FeatureSchema::fromFile(dirname(__DIR__, 2) . '/config/feature_schema.json');
    }

    /** @return array<string, float|null> */
    private function defaults(): array
    {
        $out = [];
        foreach ($this->schema->all() as $f) {
            $out[$f['name']] = $f['default'];
        }

        return $out;
    }

    public function testSchemaHas27RawInputsIncludingRawWind(): void
    {
        $names = $this->schema->names();
        self::assertCount(27, $names);
        foreach (['WD', 'WS10m', 'Aspect', 'CBFR', 'PFTk9'] as $n) {
            self::assertContains($n, $names);
        }
        self::assertNotContains('Damage01', $names);
    }

    public function testDefaultsAreValid(): void
    {
        $r = $this->schema->validate($this->defaults());
        self::assertSame([], $r['errors']);
        self::assertCount(27, $r['values']);
    }

    public function testMissingAndUnknownKeysAreRejected(): void
    {
        $inputs = $this->defaults();
        unset($inputs['CBFR']);
        $inputs['Damage01'] = 1.0;
        $r = $this->schema->validate($inputs);
        self::assertArrayHasKey('CBFR', $r['errors']);
        self::assertArrayHasKey('Damage01', $r['errors']);
    }

    public function testOutOfRangeAndNonNumericAreRejected(): void
    {
        $inputs = $this->defaults();
        $inputs['WD'] = 400.0;
        $inputs['Slope'] = 'steep';
        $r = $this->schema->validate($inputs);
        self::assertStringContainsString('between', $r['errors']['WD']);
        self::assertSame('Must be a number.', $r['errors']['Slope']);
    }

    public function testNullAllowedOnlyForNullableFeatures(): void
    {
        $inputs = $this->defaults();
        $inputs['PFTk9'] = null;
        $inputs['Elevation'] = null;
        $r = $this->schema->validate($inputs);
        self::assertArrayNotHasKey('PFTk9', $r['errors']);
        self::assertArrayHasKey('Elevation', $r['errors']);
    }

    public function testFlatAspectAndNumericStringsAccepted(): void
    {
        $inputs = $this->defaults();
        $inputs['Aspect'] = -1;
        $inputs['Slope'] = '3';
        $r = $this->schema->validate($inputs);
        self::assertSame([], $r['errors']);
        self::assertSame(-1.0, $r['values']['Aspect']);
        self::assertSame(3.0, $r['values']['Slope']);
    }
}
