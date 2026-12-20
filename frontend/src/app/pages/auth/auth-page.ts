import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { errorMessage } from '../../core/models';

/** Login and registration (mode comes from route data). */
@Component({
  selector: 'app-auth-page',
  imports: [FormsModule, RouterLink],
  templateUrl: './auth-page.html',
})
export class AuthPage {
  private readonly api = inject(ApiService);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  readonly mode: 'login' | 'register' = this.route.snapshot.data['mode'] === 'register' ? 'register' : 'login';
  readonly expired = this.route.snapshot.queryParamMap.has('expired');
  email = '';
  password = '';
  name = '';
  readonly busy = signal(false);
  readonly error = signal<string | null>(null);

  submit(): void {
    this.busy.set(true);
    this.error.set(null);
    const req = this.mode === 'register'
      ? this.api.register(this.email, this.password, this.name)
      : this.api.login(this.email, this.password);
    req.subscribe({
      next: (res) => {
        this.auth.setSession(res.token, res.user);
        const returnUrl = this.route.snapshot.queryParamMap.get('returnUrl') ?? '/buildings';
        void this.router.navigateByUrl(returnUrl);
      },
      error: (err: unknown) => {
        this.error.set(errorMessage(err));
        this.busy.set(false);
      },
    });
  }
}
