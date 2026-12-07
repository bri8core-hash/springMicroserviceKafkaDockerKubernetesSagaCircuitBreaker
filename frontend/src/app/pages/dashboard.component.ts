import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { ApiService } from '../core/api.service';
import { apiErrorMessage, formatAmount, statusTone } from '../core/format';
import { Account, PageResponse, Payment, PaymentStats, Transfer } from '../core/models';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [DecimalPipe, DatePipe, RouterLink],
  template: `
    <div class="page">
      <div class="page-head">
        <div>
          <div class="eyebrow">Branch overview</div>
          <h1>Today at a glance</h1>
          <p>Live snapshot of accounts, transfers and clearing across the two services.</p>
        </div>
        <div class="toolbar">
          <button type="button" class="btn" (click)="load()" [disabled]="loading()">Refresh</button>
          <a class="btn btn--primary" routerLink="/transfers">New transfer</a>
        </div>
      </div>

      @if (error()) {
        <div class="alert alert--bad">{{ error() }}</div>
      }

      <div class="grid grid--4">
        <div class="stat">
          <span class="stat__label">Accounts</span>
          <span class="stat__value">{{ accounts()?.totalElements ?? 0 }}</span>
          <span class="stat__hint">Open customer accounts</span>
        </div>
        <div class="stat stat--ok">
          <span class="stat__label">Page liquidity</span>
          <span class="stat__value">{{ liquidity() | number: '1.0-0' }}</span>
          <span class="stat__hint">Sum of balances on this page</span>
        </div>
        <div class="stat stat--warn">
          <span class="stat__label">In flight</span>
          <span class="stat__value">{{ inFlight() }}</span>
          <span class="stat__hint">Transfers awaiting completion</span>
        </div>
        <div class="stat stat--bad">
          <span class="stat__label">Clearing success</span>
          <span class="stat__value">{{ successRate() }}%</span>
          <span class="stat__hint">
            {{ stats()?.success ?? 0 }} of {{ stats()?.total ?? 0 }} payments
          </span>
        </div>
      </div>

      <div class="split">
        <section class="card">
          <div class="card__head">
            <span class="card__title">Recent transfers</span>
            <a class="link-btn" routerLink="/transfers">View all</a>
          </div>
          <div class="card__body card__body--flush">
            @if (loading()) {
              <div class="loading-row"><span class="spinner"></span> Loading transfers…</div>
            } @else if ((transfers()?.content ?? []).length === 0) {
              <div class="empty">
                <strong>No transfers yet</strong>
                Start a transfer to see the SAGA lifecycle here.
              </div>
            } @else {
              <div class="table-wrap">
                <table class="table">
                  <thead>
                    <tr>
                      <th>Reference</th>
                      <th>Beneficiary</th>
                      <th class="right">Amount</th>
                      <th>Status</th>
                      <th>Created</th>
                    </tr>
                  </thead>
                  <tbody>
                    @for (transfer of transfers()?.content ?? []; track transfer.id) {
                      <tr>
                        <td class="mono">{{ transfer.reference }}</td>
                        <td>
                          <div class="strong">{{ transfer.beneficiaryName }}</div>
                          <div class="small muted">
                            {{ transfer.targetAccountNumber }} · {{ transfer.targetBankCode }}
                          </div>
                        </td>
                        <td class="right money">
                          {{ transfer.amount | number: '1.2-2' }} {{ transfer.currency }}
                        </td>
                        <td>
                          <span [class]="'badge badge--' + tone(transfer.status)">
                            {{ transfer.status }}
                          </span>
                        </td>
                        <td class="small muted nowrap">{{ transfer.createdAt | date: 'dd MMM HH:mm' }}</td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
            }
          </div>
        </section>

        <section class="card">
          <div class="card__head">
            <span class="card__title">SAGA pipeline</span>
            <span class="badge badge--info">Choreography</span>
          </div>
          <div class="card__body">
            <p class="small muted" style="margin-bottom: 6px;">
              Each transfer is a distributed transaction coordinated through Kafka events. If
              clearing rejects the payment, the debit is compensated automatically.
            </p>
            <div class="saga">
              <div class="saga__step is-done">
                <b>Debit</b>
                Source account
              </div>
              <div class="saga__step is-done">
                <b>Event</b>
                FUNDS_DEBITED
              </div>
              <div class="saga__step is-current">
                <b>Clearing</b>
                External call
              </div>
              <div class="saga__step">
                <b>Complete</b>
                PAYMENT_COMPLETED
              </div>
              <div class="saga__step">
                <b>Or compensate</b>
                Credit back
              </div>
            </div>

            <div class="divider" style="margin: 18px 0;"></div>

            <div class="detail-list">
              <div class="detail-row">
                <dt>Pending payments</dt>
                <dd class="money">{{ stats()?.pending ?? 0 }}</dd>
              </div>
              <div class="detail-row">
                <dt>Processing</dt>
                <dd class="money">{{ stats()?.processing ?? 0 }}</dd>
              </div>
              <div class="detail-row">
                <dt>Failed</dt>
                <dd class="money">{{ stats()?.failed ?? 0 }}</dd>
              </div>
            </div>
          </div>
        </section>
      </div>

      <section class="card">
        <div class="card__head">
          <span class="card__title">Latest clearing activity</span>
          <a class="link-btn" routerLink="/payments">Open payments</a>
        </div>
        <div class="card__body card__body--flush">
          @if ((payments()?.content ?? []).length === 0) {
            <div class="empty">
              <strong>No payments recorded</strong>
              Payments appear after a transfer is debited and picked up by the processor.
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
                    <th>Clearing reference</th>
                  </tr>
                </thead>
                <tbody>
                  @for (payment of payments()?.content ?? []; track payment.id) {
                    <tr>
                      <td class="mono">{{ payment.transferReference }}</td>
                      <td>{{ payment.beneficiaryName }}</td>
                      <td class="right money">
                        {{ payment.amount | number: '1.2-2' }} {{ payment.currency }}
                      </td>
                      <td class="right">{{ payment.attempts }}</td>
                      <td>
                        <span [class]="'badge badge--' + tone(payment.status)">
                          {{ payment.status }}
                        </span>
                      </td>
                      <td class="mono small">{{ payment.externalReference || '—' }}</td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          }
        </div>
      </section>
    </div>
  `
})
export class DashboardComponent implements OnInit {
  private readonly api = inject(ApiService);

  readonly loading = signal(true);
  readonly error = signal<string | null>(null);

  readonly accounts = signal<PageResponse<Account> | null>(null);
  readonly transfers = signal<PageResponse<Transfer> | null>(null);
  readonly payments = signal<PageResponse<Payment> | null>(null);
  readonly stats = signal<PaymentStats | null>(null);

  readonly liquidity = computed(() =>
    (this.accounts()?.content ?? []).reduce((sum, account) => sum + Number(account.balance ?? 0), 0)
  );

  readonly inFlight = computed(
    () =>
      (this.transfers()?.content ?? []).filter((transfer) =>
        ['INITIATED', 'DEBITED', 'COMPENSATING'].includes(transfer.status)
      ).length
  );

  readonly successRate = computed(() => {
    const stats = this.stats();
    if (!stats || stats.total === 0) {
      return 0;
    }
    return Math.round((stats.success / stats.total) * 100);
  });

  readonly formatAmount = formatAmount;

  ngOnInit(): void {
    this.load();
  }

  tone(status: string): string {
    return statusTone(status);
  }

  load(): void {
    this.loading.set(true);
    this.error.set(null);

    forkJoin({
      accounts: this.api.accounts(undefined, 0, 10),
      transfers: this.api.transfers('', undefined, 0, 10),
      payments: this.api.payments('', 0, 8),
      stats: this.api.paymentStats()
    }).subscribe({
      next: (result) => {
        this.accounts.set(result.accounts);
        this.transfers.set(result.transfers);
        this.payments.set(result.payments);
        this.stats.set(result.stats);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        this.loading.set(false);
        this.error.set(apiErrorMessage(err));
      }
    });
  }
}
