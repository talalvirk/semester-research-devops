import { Component, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { FeatureDef, FeatureValues, errorMessage, groupFeatures } from '../../core/models';

/** Manual prediction form, grouped by schema group, pre-filled with training medians. */
@Component({
  selector: 'app-predict-page',
  imports: [ReactiveFormsModule],
  templateUrl: './predict-page.html',
})
export class PredictPage {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  readonly groups = signal<{ group: string; features: FeatureDef[] }[]>([]);
  readonly form = new FormGroup<Record<string, FormControl<number | null>>>({});
  readonly busy = signal(false);
  readonly error = signal<string | null>(null);
  private schema: FeatureDef[] = [];

  constructor() {
    this.api.featureSchema().subscribe({
      next: (schema) => {
        this.schema = schema;
        for (const f of schema) {
          const validators = [Validators.min(f.min), Validators.max(f.max)];
          if (!f.nullable) {
            validators.push(Validators.required);
          }
          this.form.addControl(f.name, new FormControl<number | null>(f.default, validators));
        }
        this.groups.set(groupFeatures(schema));
      },
      error: (e: unknown) => this.error.set(errorMessage(e)),
    });
  }

  resetToMedians(): void {
    for (const f of this.schema) {
      this.form.controls[f.name]?.setValue(f.default);
    }
  }

  invalid(name: string): boolean {
    const c = this.form.controls[name];
    return !!c && c.invalid && (c.dirty || c.touched);
  }

  submit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const inputs: FeatureValues = {};
    for (const f of this.schema) {
      const v = this.form.controls[f.name]?.value;
      inputs[f.name] = v === null || v === undefined || (v as unknown) === '' ? null : Number(v);
    }
    this.busy.set(true);
    this.error.set(null);
    this.api.predictInputs(inputs).subscribe({
      next: (p) => void this.router.navigate(['/predictions', p.id]),
      error: (e: unknown) => {
        this.error.set(errorMessage(e));
        this.busy.set(false);
      },
    });
  }
}
