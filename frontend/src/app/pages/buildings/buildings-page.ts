import { Component, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { Building, Page, errorMessage } from '../../core/models';

/** Paginated, filterable catalog of held-out test buildings. */
@Component({
  selector: 'app-buildings-page',
  imports: [FormsModule, RouterLink, DecimalPipe],
  templateUrl: './buildings-page.html',
})
export class BuildingsPage {
  private readonly api = inject(ApiService);

  search = '';
  cbfrMin = '';
  cbfrMax = '';
  flat = '';
  readonly page = signal(1);
  readonly data = signal<Page<Building> | null>(null);
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);

  constructor() {
    this.load();
  }

  applyFilters(): void {
    this.page.set(1);
    this.load();
  }

  reset(): void {
    this.search = '';
    this.cbfrMin = '';
    this.cbfrMax = '';
    this.flat = '';
    this.applyFilters();
  }

  go(page: number): void {
    this.page.set(page);
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.error.set(null);
    this.api
      .buildings({
        page: this.page(),
        per_page: 20,
        search: this.search.trim(),
        cbfr_min: this.cbfrMin,
        cbfr_max: this.cbfrMax,
        flat: this.flat,
      })
      .subscribe({
        next: (d) => {
          this.data.set(d);
          this.loading.set(false);
        },
        error: (e: unknown) => {
          this.error.set(errorMessage(e));
          this.loading.set(false);
        },
      });
  }
}
