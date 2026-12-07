import { Component, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';

import { AuthService } from '../core/auth.service';
import { apiErrorMessage } from '../core/format';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [ReactiveFormsModule],
  template: `
    <div class="auth-wrap">
      <section class="auth-brand">
        <div class="auth-brand__top">
          <div class="brand-mark">M</div>
          <div class="brand-name">
            <strong>Meridian Bank</strong>
            <span>Front Office</span>
          </div>
        </div>

        <div>
          <h1>Banking operations,<br /><span>orchestrated end to end.</span></h1>
          <p>
            Onboard customers, open accounts, move money and follow every transfer through
            its SAGA lifecycle — with live clearing status and automatic compensation.
          </p>

          <div class="auth-brand__features">
            <div class="auth-brand__feature">
              <span class="auth-dot"></span>
              <span><b>JWT secured</b> — the gateway validates every request before routing.</span>
            </div>
            <div class="auth-brand__feature">
              <span class="auth-dot"></span>
              <span><b>Event driven</b> — Kafka choreography keeps accounts and payments in sync.</span>
            </div>
            <div class="auth-brand__feature">
              <span class="auth-dot"></span>
              <span><b>Resilient by design</b> — circuit breakers protect the clearing call.</span>
            </div>
            <div class="auth-brand__feature">
              <span class="auth-dot"></span>
              <span><b>Audit ready</b> — transactional outbox and idempotent consumers.</span>
            </div>
          </div>
        </div>

        <div class="auth-brand__foot">
          Meridian Bank demo environment · Spring Boot 3 · Angular 19 · Kafka · MySQL
        </div>
      </section>

      <section class="auth-form-side">
        <div class="auth-card">
          <div class="eyebrow">Staff sign in</div>
          <h2>Welcome back</h2>
          <p>Use your front office credentials to access the branch console.</p>

          @if (error()) {
            <div class="alert alert--bad" role="alert">{{ error() }}</div>
          }

          <form class="auth-form" [formGroup]="form" (ngSubmit)="submit()" style="margin-top: 18px;">
            <div class="field">
              <label for="username">Username</label>
              <input
                id="username"
                formControlName="username"
                autocomplete="username"
                placeholder="teller1"
              />
              @if (form.controls.username.touched && form.controls.username.invalid) {
                <span class="hint">Username is required.</span>
              }
            </div>

            <div class="field">
              <label for="password">Password</label>
              <input
                id="password"
                type="password"
                formControlName="password"
                autocomplete="current-password"
                placeholder="••••••••"
              />
              @if (form.controls.password.touched && form.controls.password.invalid) {
                <span class="hint">Password is required.</span>
              }
            </div>

            <button class="btn btn--primary btn--block" type="submit" [disabled]="loading()">
              @if (loading()) {
                <span class="spinner" style="width: 15px; height: 15px; border-width: 2px;"></span>
                Signing in…
              } @else {
                Sign in to the console
              }
            </button>
          </form>

          <div class="demo-users">
            <div class="demo-users__title">Demo accounts — click to fill</div>
            <div class="demo-users__list">
              @for (user of demoUsers; track user.username) {
                <button type="button" class="demo-chip" (click)="useDemo(user.username, user.password)">
                  <span><strong>{{ user.label }}</strong> · {{ user.username }}</span>
                  <code>{{ user.password }}</code>
                </button>
              }
            </div>
          </div>
        </div>
      </section>
    </div>
  `
})
export class LoginComponent {
  private readonly fb = inject(NonNullableFormBuilder);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  readonly loading = signal(false);
  readonly error = signal<string | null>(null);

  readonly demoUsers = [
    { label: 'Teller', username: 'teller1', password: 'Teller@123' },
    { label: 'Manager', username: 'manager1', password: 'Manager@123' },
    { label: 'Admin', username: 'admin', password: 'Admin@123' }
  ];

  readonly form = this.fb.group({
    username: ['teller1', [Validators.required]],
    password: ['Teller@123', [Validators.required]]
  });

  constructor() {
    if (this.auth.isAuthenticated()) {
      void this.router.navigate(['/dashboard']);
    }
  }

  useDemo(username: string, password: string): void {
    this.form.setValue({ username, password });
    this.error.set(null);
  }

  submit(): void {
    if (this.loading()) {
      return;
    }
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.loading.set(true);
    this.error.set(null);

    this.auth.login(this.form.getRawValue()).subscribe({
      next: () => {
        const returnUrl = this.route.snapshot.queryParamMap.get('returnUrl') ?? '/dashboard';
        void this.router.navigateByUrl(returnUrl);
      },
      error: (err: unknown) => {
        this.loading.set(false);
        this.error.set(apiErrorMessage(err));
      }
    });
  }
}
