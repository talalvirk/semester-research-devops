import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { DatePipe, DecimalPipe, PercentPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { Prediction, errorMessage } from '../../core/models';
import { barWidth, compass, riskBand } from './risk';

/** Prediction result: probability, engineered wind features, contributions, disclaimer, verify. */
@Component({
  selector: 'app-prediction-detail-page',
  imports: [RouterLink, DecimalPipe, PercentPipe, DatePipe, FormsModule],
  templateUrl: './prediction-detail-page.html',
})
export class PredictionDetailPage implements OnInit {
  private readonly api = inject(ApiService);

  readonly id = input.required<string>();
  readonly prediction = signal<Prediction | null>(null);
  readonly error = signal<string | null>(null);
  readonly verifying = signal(false);
  observed: '' | '0' | '1' = '';

  readonly band = computed(() => {
    const p = this.prediction();
    return p ? riskBand(p.probability_damage) : 'low';
  });
  readonly maxAbs = computed(() =>
    Math.max(0, ...(this.prediction()?.top_contributions ?? []).map((c) => Math.abs(c.delta_vs_median))),
  );
  readonly windFrom = computed(() => compass(this.prediction()?.inputs['WD']));

  readonly barWidth = barWidth;

  ngOnInit(): void {
    this.api.prediction(Number(this.id())).subscribe({
      next: (p) => this.prediction.set(p),
      error: (e: unknown) => this.error.set(errorMessage(e)),
    });
  }

  verify(): void {
    const p = this.prediction();
    if (!p) {
      return;
    }
    const observed = p.source === 'manual' ? (Number(this.observed) as 0 | 1) : undefined;
    if (p.source === 'manual' && this.observed === '') {
      this.error.set('Choose the observed outcome first.');
      return;
    }
    this.verifying.set(true);
    this.error.set(null);
    this.api.verify(p.id, observed).subscribe({
      next: (updated) => {
        this.prediction.set(updated);
        this.verifying.set(false);
      },
      error: (e: unknown) => {
        this.error.set(errorMessage(e));
        this.verifying.set(false);
      },
    });
  }
}
