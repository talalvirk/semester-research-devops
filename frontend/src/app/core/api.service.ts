import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, map, shareReplay } from 'rxjs';
import {
  AuthResponse, Building, FeatureDef, FeatureValues, Health, Page,
  Prediction, PredictionSummary, Stats, User,
} from './models';

/** Thin typed client for the PHP backend. Base URL is /api (proxied by nginx). */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  private readonly base = '/api';
  private schema$?: Observable<FeatureDef[]>;

  register(email: string, password: string, name: string): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${this.base}/auth/register`, { email, password, name });
  }

  login(email: string, password: string): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${this.base}/auth/login`, { email, password });
  }

  me(): Observable<User> {
    return this.http.get<{ user: User }>(`${this.base}/auth/me`).pipe(map((r) => r.user));
  }

  health(): Observable<Health> {
    return this.http.get<Health>(`${this.base}/health`);
  }

  featureSchema(): Observable<FeatureDef[]> {
    this.schema$ ??= this.http
      .get<{ features: FeatureDef[] }>(`${this.base}/feature-schema`)
      .pipe(map((r) => r.features), shareReplay(1));
    return this.schema$;
  }

  buildings(query: Record<string, string | number | undefined>): Observable<Page<Building>> {
    let params = new HttpParams();
    for (const [k, v] of Object.entries(query)) {
      if (v !== undefined && v !== '') {
        params = params.set(k, String(v));
      }
    }
    return this.http.get<Page<Building>>(`${this.base}/buildings`, { params });
  }

  building(id: string): Observable<Building> {
    return this.http.get<Building>(`${this.base}/buildings/${encodeURIComponent(id)}`);
  }

  predictBuilding(buildingId: string): Observable<Prediction> {
    return this.http.post<Prediction>(`${this.base}/predictions`, { building_id: buildingId });
  }

  predictInputs(inputs: FeatureValues): Observable<Prediction> {
    return this.http.post<Prediction>(`${this.base}/predictions`, { inputs });
  }

  predictions(page = 1, perPage = 20): Observable<Page<PredictionSummary>> {
    const params = new HttpParams().set('page', page).set('per_page', perPage);
    return this.http.get<Page<PredictionSummary>>(`${this.base}/predictions`, { params });
  }

  prediction(id: number): Observable<Prediction> {
    return this.http.get<Prediction>(`${this.base}/predictions/${id}`);
  }

  verify(id: number, observedDamage?: 0 | 1): Observable<Prediction> {
    const body = observedDamage === undefined ? {} : { observed_damage: observedDamage };
    return this.http.post<Prediction>(`${this.base}/predictions/${id}/verify`, body);
  }

  stats(): Observable<Stats> {
    return this.http.get<Stats>(`${this.base}/stats`);
  }
}
