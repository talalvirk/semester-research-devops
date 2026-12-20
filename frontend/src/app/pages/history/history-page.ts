import { Component, inject, signal } from '@angular/core';
import { DatePipe, PercentPipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { Page, PredictionSummary, errorMessage } from '../../core/models';

@Component({
  selector: 'app-history-page',
  imports: [RouterLink, DatePipe, PercentPipe],
  templateUrl: './history-page.html',
})
export class HistoryPage {
  private readonly api = inject(ApiService);
  readonly data = signal<Page<PredictionSummary> | null>(null);
  readonly error = signal<string | null>(null);

  constructor() {
    this.go(1);
  }

  go(page: number): void {
    this.api.predictions(page, 20).subscribe({
      next: (d) => this.data.set(d),
      error: (e: unknown) => this.error.set(errorMessage(e)),
    });
  }
}
