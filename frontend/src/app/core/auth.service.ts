import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, tap } from 'rxjs';

import { LoginRequest, LoginResponse, UserProfile } from './models';

const TOKEN_KEY = 'bfo.access-token';
const PROFILE_KEY = 'bfo.profile';

function readStoredProfile(): UserProfile | null {
  try {
    const raw = localStorage.getItem(PROFILE_KEY);
    if (!raw) {
      return null;
    }
    return JSON.parse(raw) as UserProfile;
  } catch {
    return null;
  }
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);

  private readonly tokenState = signal<string | null>(localStorage.getItem(TOKEN_KEY));
  private readonly profileState = signal<UserProfile | null>(readStoredProfile());

  readonly token = this.tokenState.asReadonly();
  readonly profile = this.profileState.asReadonly();
  readonly isAuthenticated = computed(() => !!this.tokenState());
  readonly roles = computed(() => this.profileState()?.roles ?? []);
  readonly displayName = computed(() => this.profileState()?.fullName ?? this.profileState()?.username ?? '');
  readonly primaryRole = computed(() => this.roles()[0] ?? 'USER');

  login(credentials: LoginRequest): Observable<LoginResponse> {
    return this.http.post<LoginResponse>('/api/auth/login', credentials).pipe(
      tap((response) => {
        const expiresAt =
          Math.floor(Date.now() / 1000) + Math.max(60, response.expiresInSeconds || 3600);
        const profile: UserProfile = {
          username: response.username,
          fullName: response.fullName,
          roles: response.roles ?? [],
          customerId: response.customerId ?? null,
          expiresAtEpochSeconds: expiresAt
        };
        localStorage.setItem(TOKEN_KEY, response.accessToken);
        localStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
        this.tokenState.set(response.accessToken);
        this.profileState.set(profile);
      })
    );
  }

  logout(redirect = true): void {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(PROFILE_KEY);
    this.tokenState.set(null);
    this.profileState.set(null);
    if (redirect) {
      void this.router.navigate(['/login']);
    }
  }

  hasRole(...roles: string[]): boolean {
    return this.roles().some((role) => roles.includes(role));
  }
}
