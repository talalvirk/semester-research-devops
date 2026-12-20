import { Component, inject, signal } from '@angular/core';
import { KeyValuePipe, PercentPipe } from '@angular/common';
import { ApiService } from '../../core/api.service';
import { Health, Stats, StatsBlock, errorMessage } from '../../core/models';

@Component({
  selector: 'app-stats-page',
  imports: [PercentPipe, KeyValuePipe],
  templateUrl: './stats-page.html',
})
export class StatsPage {
  private readonly api = inject(ApiService);
  readonly stats = signal<Stats | null>(null);
  readonly health = signal<Health | null>(null);
  readonly error = signal<string | null>(null);

  readonly scopes: { key: keyof Stats; title: string }[] = [
    { key: 'user', title: 'Your predictions' },
    { key: 'global', title: 'All users' },
  ];

  constructor() {
    this.api.stats().subscribe({
      next: (s) => this.stats.set(s),
      error: (e: unknown) => this.error.set(errorMessage(e)),
    });
    this.api.health().subscribe({
      next: (h) => this.health.set(h),
      error: () => this.health.set(null),
    });
  }

  block(s: Stats, key: keyof Stats): StatsBlock {
    return s[key];
  }
}
