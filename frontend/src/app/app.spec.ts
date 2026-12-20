import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { App } from './app';
import { AuthService } from './core/auth.service';

describe('App shell', () => {
  beforeEach(async () => {
    localStorage.clear();
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter([])],
    }).compileComponents();
  });

  it('shows the brand and hides navigation when logged out', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('.brand')?.textContent).toContain('Wildfire Damage');
    expect(el.querySelector('nav')).toBeNull();
    expect(el.querySelector('.footer')?.textContent).toContain('not emergency guidance');
  });

  it('shows navigation and the user email when logged in', async () => {
    TestBed.inject(AuthService).setSession('tok', { id: 1, email: 'a@example.com', name: 'A', created_at: '' });
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelectorAll('nav a').length).toBe(4);
    expect(el.querySelector('.who')?.textContent).toContain('a@example.com');
  });
});
