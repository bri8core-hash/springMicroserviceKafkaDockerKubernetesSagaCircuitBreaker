import { Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';

import { AuthService } from '../core/auth.service';
import { initials } from '../core/format';
import { NotificationService } from '../core/notification.service';

interface NavItem {
  label: string;
  path: string;
  icon: string;
  hint: string;
}

@Component({
  selector: 'app-shell',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    <div class="shell">
      <aside class="sidebar" [class.is-open]="menuOpen()">
        <div class="sidebar__brand">
          <div class="brand-mark">M</div>
          <div class="brand-name">
            <strong>Meridian Bank</strong>
            <span>Front Office</span>
          </div>
        </div>

        <nav class="nav" aria-label="Primary">
          <div class="nav__label">Operations</div>
          @for (item of navItems; track item.path) {
            <a
              class="nav__link"
              [routerLink]="item.path"
              routerLinkActive="is-active"
              (click)="menuOpen.set(false)"
            >
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path [attr.d]="item.icon" />
              </svg>
              {{ item.label }}
            </a>
          }
        </nav>

        <div class="sidebar__user">
          <div class="avatar">{{ initials(auth.displayName()) }}</div>
          <div style="min-width: 0;">
            <div class="sidebar__user-name">{{ auth.displayName() || auth.profile()?.username }}</div>
            <div class="sidebar__user-role">{{ auth.primaryRole() }}</div>
          </div>
        </div>
      </aside>

      <div class="backdrop" [class.is-open]="menuOpen()" (click)="menuOpen.set(false)"></div>

      <div class="main">
        <header class="topbar">
          <div style="display: flex; align-items: center; gap: 12px;">
            <button
              type="button"
              class="btn btn--ghost menu-btn"
              aria-label="Toggle navigation"
              (click)="menuOpen.set(!menuOpen())"
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
            <div class="topbar__title">
              <strong>{{ pageTitle() }}</strong>
              <span>Meridian Bank · Front Office console</span>
            </div>
          </div>

          <div class="topbar__actions">
            <span class="chip">{{ auth.primaryRole() }}</span>
            <button type="button" class="btn btn--sm" (click)="logout()">Sign out</button>
          </div>
        </header>

        <main class="content">
          <router-outlet />
        </main>
      </div>

      <div class="toasts" aria-live="polite">
        @for (toast of notifications.toasts(); track toast.id) {
          <div class="toast" [class.toast--ok]="toast.tone === 'ok'" [class.toast--bad]="toast.tone === 'bad'">
            <span>{{ toast.text }}</span>
            <button type="button" aria-label="Dismiss" (click)="notifications.dismiss(toast.id)">×</button>
          </div>
        }
      </div>
    </div>
  `
})
export class ShellComponent {
  readonly auth = inject(AuthService);
  readonly notifications = inject(NotificationService);
  readonly initials = initials;

  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);

  readonly menuOpen = signal(false);
  readonly pageTitle = signal(this.titleFor(this.router.url));

  readonly navItems: NavItem[] = [
    {
      label: 'Dashboard',
      path: '/dashboard',
      hint: 'Overview',
      icon: 'M4 13h6V4H4v9zm10 7h6v-9h-6v9zM4 20h6v-4H4v4zm10-13h6V4h-6v3z'
    },
    {
      label: 'Customers',
      path: '/customers',
      hint: 'KYC',
      icon: 'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zm13 10v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75'
    },
    {
      label: 'Accounts',
      path: '/accounts',
      hint: 'Ledger',
      icon: 'M3 9.5 12 4l9 5.5M5 10v9m5-9v9m4-9v9m5-9v9M3 21h18M3 7h18'
    },
    {
      label: 'Transfers',
      path: '/transfers',
      hint: 'SAGA',
      icon: 'M4 7h13m0 0-3-3m3 3-3 3M20 17H7m0 0 3-3m-3 3 3 3'
    },
    {
      label: 'Payments',
      path: '/payments',
      hint: 'Clearing',
      icon: 'M2 7h20v10H2zM2 11h20M6 15h4'
    }
  ];

  constructor() {
    this.router.events
      .pipe(
        filter((event): event is NavigationEnd => event instanceof NavigationEnd),
        takeUntilDestroyed(this.destroyRef)
      )
      .subscribe((event) => {
        this.pageTitle.set(this.titleFor(event.urlAfterRedirects));
        this.menuOpen.set(false);
      });
  }

  logout(): void {
    this.auth.logout();
  }

  private titleFor(url: string): string {
    if (url.includes('/customers')) {
      return 'Customers';
    }
    if (url.includes('/accounts')) {
      return 'Accounts';
    }
    if (url.includes('/transfers')) {
      return 'Transfers';
    }
    if (url.includes('/payments')) {
      return 'Payments';
    }
    return 'Dashboard';
  }
}
