import { Component, OnInit, inject, input, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { Router, RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';
import { ApiService } from '../../core/api.service';
import { Building, FeatureDef, errorMessage, groupFeatures } from '../../core/models';

/** One catalog building: its 27 inputs grouped by theme, and a Predict action. */
@Component({
  selector: 'app-building-detail-page',
  imports: [RouterLink, DecimalPipe],
  templateUrl: './building-detail-page.html',
})
export class BuildingDetailPage implements OnInit {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  /** Route param (component input binding). */
  readonly id = input.required<string>();
  readonly building = signal<Building | null>(null);
  readonly groups = signal<{ group: string; features: FeatureDef[] }[]>([]);
  readonly error = signal<string | null>(null);
  readonly predicting = signal(false);

  ngOnInit(): void {
    forkJoin([this.api.building(this.id()), this.api.featureSchema()]).subscribe({
      next: ([b, schema]) => {
        this.building.set(b);
        this.groups.set(groupFeatures(schema));
      },
      error: (e: unknown) => this.error.set(errorMessage(e)),
    });
  }

  predict(): void {
    const b = this.building();
    if (!b) {
      return;
    }
    this.predicting.set(true);
    this.error.set(null);
    this.api.predictBuilding(b.id).subscribe({
      next: (p) => void this.router.navigate(['/predictions', p.id]),
      error: (e: unknown) => {
        this.error.set(errorMessage(e));
        this.predicting.set(false);
      },
    });
  }
}
