import { TestBed } from '@angular/core/testing';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { Component } from '@angular/core';

@Component({ template: '' })
class Blank {}
import { ApiService } from './api.service';
import { AuthService } from './auth.service';
import { authInterceptor } from './auth.interceptor';

describe('ApiService + auth interceptor', () => {
  let api: ApiService;
  let http: HttpTestingController;
  let auth: AuthService;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [
        provideRouter([{ path: 'login', component: Blank }]),
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    api = TestBed.inject(ApiService);
    http = TestBed.inject(HttpTestingController);
    auth = TestBed.inject(AuthService);
  });

  afterEach(() => http.verify());

  it('posts login credentials to /api/auth/login', () => {
    api.login('a@example.com', 'password1').subscribe();
    const req = http.expectOne('/api/auth/login');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ email: 'a@example.com', password: 'password1' });
    req.flush({ token: 't', user: {}, token_type: 'Bearer' });
  });

  it('adds the bearer token once logged in', () => {
    auth.setSession('secret-token', { id: 1, email: 'a@example.com', name: 'A', created_at: '' });
    api.predictBuilding('31').subscribe();
    const req = http.expectOne('/api/predictions');
    expect(req.request.headers.get('Authorization')).toBe('Bearer secret-token');
    expect(req.request.body).toEqual({ building_id: '31' });
    req.flush({});
  });

  it('drops empty filters from the catalog query', () => {
    api.buildings({ page: 2, per_page: 20, search: '', flat: '1' }).subscribe();
    const req = http.expectOne((r) => r.url === '/api/buildings');
    expect(req.request.params.get('page')).toBe('2');
    expect(req.request.params.get('flat')).toBe('1');
    expect(req.request.params.has('search')).toBe(false);
    req.flush({ items: [], total: 0, page: 2, per_page: 20, pages: 1 });
  });

  it('sends observed_damage only for manual verification', () => {
    api.verify(5).subscribe();
    expect(http.expectOne('/api/predictions/5/verify').request.body).toEqual({});
    api.verify(6, 1).subscribe();
    expect(http.expectOne('/api/predictions/6/verify').request.body).toEqual({ observed_damage: 1 });
    http.match(() => true).forEach((r) => r.flush({}));
  });

  it('logs out when an authenticated call returns 401', () => {
    auth.setSession('stale', { id: 1, email: 'a@example.com', name: 'A', created_at: '' });
    api.stats().subscribe({ error: () => undefined });
    http.expectOne('/api/stats').flush({ error: 'Invalid or expired token.' }, { status: 401, statusText: 'Unauthorized' });
    expect(auth.isLoggedIn()).toBe(false);
  });

  it('caches the feature schema', () => {
    api.featureSchema().subscribe();
    api.featureSchema().subscribe();
    http.expectOne('/api/feature-schema').flush({ features: [] });
  });
});
