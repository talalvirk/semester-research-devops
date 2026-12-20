import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { ApiService } from '../../core/api.service';
import { Prediction } from '../../core/models';
import { PredictionDetailPage } from './prediction-detail-page';

const prediction: Prediction = {
  id: 7,
  source: 'catalog',
  building_id: '31',
  probability_damage: 0.8123,
  predicted_class: 1,
  predicted_label: 'damage',
  model_version: '1.0.0',
  verification: { verified: false, observed_damage: null, is_correct: null, verified_at: null },
  created_at: '2026-12-20T10:00:00Z',
  threshold: 0.5,
  engineered_features: { Wind_U: 6.41, Wind_V: 3.7, Wind_Slope_Alignment: null },
  top_contributions: [
    { feature: 'CBFR', delta_vs_median: 0.2 },
    { feature: 'MinRH', delta_vs_median: -0.1 },
  ],
  explanation_method: 'local sensitivity',
  inputs: { WD: 240, WS10m: 7.4, Aspect: -1 },
  disclaimer: 'Research estimate. It is not a forecast and not emergency guidance.',
};

describe('PredictionDetailPage', () => {
  let fixture: ComponentFixture<PredictionDetailPage>;
  const verify = vi.fn();

  beforeEach(async () => {
    verify.mockReset();
    verify.mockReturnValue(of({
      ...prediction,
      verification: { verified: true, observed_damage: 1, is_correct: true, verified_at: 'now', observed_damage_class: 'Destroyed (>50%)' },
    }));
    await TestBed.configureTestingModule({
      imports: [PredictionDetailPage],
      providers: [
        provideRouter([]),
        { provide: ApiService, useValue: { prediction: () => of(prediction), verify } },
      ],
    }).compileComponents();
    fixture = TestBed.createComponent(PredictionDetailPage);
    fixture.componentRef.setInput('id', '7');
    await fixture.whenStable();
  });

  it('renders probability, engineered features, contributions and the disclaimer', () => {
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('[data-testid="probability"]')?.textContent?.trim()).toBe('81.2%');
    expect(el.textContent).toContain('6.41');
    expect(el.textContent).toContain('n/a (flat terrain)');
    expect(el.textContent).toContain('(from SW)');
    expect(el.querySelectorAll('.contrib li').length).toBe(2);
    expect(el.querySelector('.disclaimer')?.textContent).toContain('not emergency guidance');
    expect(el.querySelector('.result')?.classList).toContain('band-high');
  });

  it('verifies a catalog prediction without asking for a label', async () => {
    const el = fixture.nativeElement as HTMLElement;
    (el.querySelector('.verify button') as HTMLButtonElement).click();
    await fixture.whenStable();
    expect(verify).toHaveBeenCalledWith(7, undefined);
    expect(el.querySelector('.verify')?.textContent).toContain('prediction correct');
    expect(el.querySelector('.verify')?.textContent).toContain('Destroyed (>50%)');
  });
});
