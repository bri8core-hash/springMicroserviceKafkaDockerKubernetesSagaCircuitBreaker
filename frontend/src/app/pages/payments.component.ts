import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { forkJoin } from 'rxjs';

import { ApiService } from '../core/api.service';
import { apiErrorMessage, statusTone } from '../core/format';
import { PageResponse, Payment, PaymentStats, PaymentStatus } from '../core/models';
import { NotificationService } from '../core/notification.service';

@Component({
  selector: 'app-payments',
  standalone: true,
  imports: [DecimalPipe, DatePipe],
  template: `
    <div class="page">
      <div class="page-head">
        <div>
          <div class="eyebrow">Clearing &amp; settlement</div>
          <h1>Payments</h1>
          <p>Inspect the payment participant: retries, clearing references and permanent failures.</p>
        </div>
        <button type="button" class="btn" (click)="refresh()" [disabled]="loading()">Refresh</button>
      </div>

      @if (error()) {
        <div class="alert alert--bad">{{ error() }}</div>
      }

      <div class="grid grid--4">
        <div class="stat">
          <span class="stat__label">Total payments</span>
          <span class="stat__value">{{ stats()?.total ?? 0 }}</span>
          <span class="stat__hint">Accepted from the SAGA</span>
        </div>
        <div class="stat stat--warn">
          <span class="stat__label">Pending</span>
          <span class="stat__value">{{ stats()?.pending ?? 0 }}</span>
          <span class="stat__hint">{{ stats()?.processing ?? 0 }} currently processing</span>
        </div>
        <div class="stat stat--ok">
          <span class="stat__label">Successful</span>
          <span class="stat__value">{{ stats()?.success ?? 0 }}</span>
          <span class="stat__hint">Cleared by the external house</span>
        </div>
        <div class="stat stat--bad">
          <span class="stat__label">Failed</span>
          <span class="stat__value">{{ stats()?.failed ?? 0 }}</span>
          <span class="stat__hint">Rejected or retries exhausted</span>
        </div>
      </div>

      <div class="split">
        <section class="card">
          <div class="card__head">
            <span class="card__title">Payment journal</span>
            <span class="small muted">{{ pageData()?.totalElements ?? 0 }} records</span>
          </div>
          <div class="card__body">
            <div class="tabs">
              @for (filter of filters; track filter.value) {
                <button
                  type="button"
                  class="tab"
                  [class.is-active]="status() === filter.value"
                  (click)="changeFilter(filter.value)"
                >
                  {{ filter.label }}
                </button>
              }
            </div>
          </div>
          <div class="card__body card__body--flush">
            @if (loading()) {
              <div class="loading-row"><span class="spinner"></span> Loading payments…</div>
            } @else if ((pageData()?.content ?? []).length === 0) {
              <div class="empty">
                <strong>No payments in this view</strong>
                Payments are created when account-service emits FUNDS_DEBITED.
              </div>
            } @else {
              <div class="table-wrap">
                <table class="table">
                  <thead>
                    <tr>
                      <th>Transfer</th>
                      <th>Beneficiary</th>
                      <th class="right">Amount</th>
                      <th class="right">Attempts</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    @for (payment of pageData()?.content ?? []; track payment.id) {
                      <tr
                        class="is-clickable"
                        [class.is-selected]="selected()?.id === payment.id"
                        (click)="select(payment)"
                      >
                        <td class="mono">{{ payment.transferReference }}</td>
                        <td>{{ payment.beneficiaryName }}</td>
                        <td class="right money">
                          {{ payment.amount | number: '1.2-2' }} {{ payment.currency }}
                        </td>
                        <td class="right">{{ payment.attempts }}</td>
                        <td>
                          <span [class]="'badge badge--' + tone(payment.status)">{{ payment.status }}</span>
                        </td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>

              <div class="pagination">
                <span>Page {{ (pageData()?.page ?? 0) + 1 }} of {{ (pageData()?.totalPages ?? 0) || 1 }}</span>
                <div class="pagination__buttons">
                  <button type="button" class="btn btn--sm" (click)="load(page() - 1)" [disabled]="page() === 0">
                    Previous
                  </button>
                  <button
                    type="button"
                    class="btn btn--sm"
                    (click)="load(page() + 1)"
                    [disabled]="page() + 1 >= (pageData()?.totalPages ?? 1)"
                  >
                    Next
                  </button>
                </div>
              </div>
            }
          </div>
        </section>

        <section class="card">
          @if (selected(); as payment) {
            <div class="card__head">
              <span class="card__title">Payment detail</span>
              <span [class]="'badge badge--' + tone(payment.status)">{{ payment.status }}</span>
            </div>
            <div class="card__body">
              @if (payment.status === 'PENDING' && payment.nextAttemptAt) {
                <div class="alert alert--info" style="margin-bottom: 12px;">
                  Waiting for the next attempt at
                  {{ payment.nextAttemptAt | date: 'HH:mm:ss' }}.
                </div>
              }
              @if (payment.failureReason) {
                <div class="alert alert--bad" style="margin-bottom: 12px;">
                  {{ payment.failureReason }}
                </div>
              }

              <div class="detail-list">
                <div class="detail-row">
                  <dt>Transfer</dt>
                  <dd class="mono">{{ payment.transferReference }}</dd>
                </div>
                <div class="detail-row">
                  <dt>Beneficiary</dt>
                  <dd>{{ payment.beneficiaryName }}</dd>
                </div>
                <div class="detail-row">
                  <dt>Route</dt>
                  <dd class="small">
                    {{ payment.sourceAccountNumber }} → {{ payment.targetBankCode }}
                    {{ payment.targetAccountNumber }}
                  </dd>
                </div>
                <div class="detail-row">
                  <dt>Amount</dt>
                  <dd class="money">
                    {{ payment.amount | number: '1.2-2' }} {{ payment.currency }}
                  </dd>
                </div>
                <div class="detail-row">
                  <dt>Attempts</dt>
                  <dd>{{ payment.attempts }}</dd>
                </div>
                <div class="detail-row">
                  <dt>Clearing reference</dt>
                  <dd class="mono small">{{ payment.externalReference || '—' }}</dd>
                </div>
                <div class="detail-row">
                  <dt>Created</dt>
                  <dd class="small">{{ payment.createdAt | date: 'dd MMM yyyy, HH:mm:ss' }}</dd>
                </div>
                <div class="detail-row">
                  <dt>Last update</dt>
                  <dd class="small">{{ payment.updatedAt | date: 'dd MMM yyyy, HH:mm:ss' }}</dd>
                </div>
                <div class="detail-row">
                  <dt>Processed</dt>
                  <dd class="small">
                    {{ payment.processedAt ? (payment.processedAt | date: 'dd MMM yyyy, HH:mm:ss') : '—' }}
                  </dd>
                </div>
              </div>

              <div class="divider" style="margin: 14px 0;"></div>
              <button type="button" class="btn btn--block" (click)="reloadSelected()">Reload from service</button>
            </div>
          } @else {
            <div class="empty">
              <strong>Select a payment</strong>
              Retry counters, clearing references and failure reasons appear here.
            </div>
          }
        </section>
      </div>
    </div>
  `
})
export class PaymentsComponent implements OnInit {
  private readonly api = inject(ApiService);
  private readonly notifications = inject(NotificationService);

  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly pageData = signal<PageResponse<Payment> | null>(null);
  readonly stats = signal<PaymentStats | null>(null);
  readonly page = signal(0);
  readonly size = 10;
  readonly status = signal<PaymentStatus | ''>('');
  readonly selected = signal<Payment | null>(null);

  readonly filters: { label: string; value: PaymentStatus | '' }[] = [
    { label: 'All', value: '' },
    { label: 'Pending', value: 'PENDING' },
    { label: 'Processing', value: 'PROCESSING' },
    { label: 'Success', value: 'SUCCESS' },
    { label: 'Failed', value: 'FAILED' }
  ];

  ngOnInit(): void {
    this.refresh();
  }

  tone(status: string): string {
    return statusTone(status);
  }

  refresh(): void {
    this.load(this.page());
  }

  changeFilter(value: PaymentStatus | ''): void {
    this.status.set(value);
    this.load(0);
  }

  load(page: number): void {
    if (page < 0) {
      return;
    }
    this.loading.set(true);
    this.error.set(null);

    forkJoin({
      payments: this.api.payments(this.status(), page, this.size),
      stats: this.api.paymentStats()
    }).subscribe({
      next: (result) => {
        this.pageData.set(result.payments);
        this.stats.set(result.stats);
        this.page.set(page);
        this.loading.set(false);
        const selected = this.selected();
        if (selected) {
          const refreshed = result.payments.content.find((payment) => payment.id === selected.id);
          if (refreshed) {
            this.selected.set(refreshed);
          }
        }
      },
      error: (err: unknown) => {
        this.loading.set(false);
        this.error.set(apiErrorMessage(err));
      }
    });
  }

  select(payment: Payment): void {
    this.selected.set(payment);
  }

  reloadSelected(): void {
    const payment = this.selected();
    if (!payment) {
      return;
    }
    this.api.payment(payment.id).subscribe({
      next: (fresh) => {
        this.selected.set(fresh);
        this.notifications.ok('Payment reloaded.');
      },
      error: (err: unknown) => this.notifications.error(apiErrorMessage(err))
    });
  }
}
