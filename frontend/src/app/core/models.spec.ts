import { HttpErrorResponse } from '@angular/common/http';
import { FeatureDef, errorMessage, groupFeatures } from './models';

const f = (name: string, group: string): FeatureDef => ({
  name, label: name, unit: '', group, min: 0, max: 1, default: 0, nullable: false, integer: false,
});

describe('models helpers', () => {
  it('groups features in schema order', () => {
    const groups = groupFeatures([f('A', 'Terrain'), f('B', 'Wind'), f('C', 'Terrain')]);
    expect(groups.map((g) => g.group)).toEqual(['Terrain', 'Wind']);
    expect(groups[0].features.map((x) => x.name)).toEqual(['A', 'C']);
  });

  it('formats API validation errors with details', () => {
    const err = new HttpErrorResponse({ status: 422, error: { error: 'Invalid feature inputs.', details: { WD: 'Must be between 1 and 360.' } } });
    expect(errorMessage(err)).toBe('Invalid feature inputs. WD: Must be between 1 and 360.');
  });

  it('reports network failures plainly', () => {
    expect(errorMessage(new HttpErrorResponse({ status: 0 }))).toBe('Cannot reach the server.');
  });
});
