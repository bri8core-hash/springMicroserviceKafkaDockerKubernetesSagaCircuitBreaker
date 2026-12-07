import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { ApiService } from '../core/api.service';
import { apiErrorMessage, statusTone } from '../core/format';
import {
  CreateTransferRequest,
  PageResponse,
  PaymentQueryResult,
  Transfer,
  TransferStatus
} from '../core/models';
import { NotificationService } from '../core/notification.service';

interface SagaStep {
  label: string;
  detail: string;
  state: string;
}

@Component({
  selector: 'app-transfers',
  standalone: true,
  imports: [ReactiveFormsModule, DecimalPipe, DatePipe],
  template: `
    <div class="page">
      <div class="page-head">
        <div>
          <div class="eyebrow">SAGA choreography</div>
          <h1>Transfers</h1>
          <p>
            Initiate a transfer, follow each Kafka event and watch compensation run if clearing
            rejects the payment.
          </p>
        </div>
        <button type="button" class="btn" (click)="load(page())" [disabled]="loading()">Refresh</button>
      </div>

      @if (error()) {
        <div class="alert alert--bad">{{ error() }}</div>
      }

      <section class="card">
        <div class="card__head">
          <span class="card__title">New transfer</span>
          <span class="badge badge--info">Idempotent</span>
        </div>
        <form class="card__body" [formGroup]="form" (ngSubmit)="submit()">
          <div class="form-grid form-grid--3">
            <div class="field">
              <label for="sourceAccountNumber">Source account</label>
              <input id="sourceAccountNumber" formControlName="sourceAccountNumber" placeholder="1000000001" />
              @if (form.controls.sourceAccountNumber.touched && form.controls.sourceAccountNumber.invalid) {
                <span class="hint">10 to 20 digits.</span>
              }
            </div>
            <div class="field">
              <label for="targetAccountNumber">Target account</label>
              <input id="targetAccountNumber" formControlName="targetAccountNumber" placeholder="1000000002" />
              @if (form.controls.targetAccountNumber.touched && form.controls.targetAccountNumber.invalid) {
                <span class="hint">10 to 20 digits.</span>
              }
            </div>
            <div class="field">
              <label for="targetBankCode">Target bank code</label>
              <input id="targetBankCode" formControlName="targetBankCode" placeholder="BANK001" />
            </div>
            <div class="field">
              <label for="beneficiaryName">Beneficiary</label>
              <input id="beneficiaryName" formControlName="beneficiaryName" placeholder="Diya Nair" />
            </div>
            <div class="field">
              <label for="amount">Amount</label>
              <input id="amount" type="number" min="0.01" step="0.01" formControlName="amount" />
            </div>
            <div class="field">
              <label for="currency">Currency</label>
              <input id="currency" formControlName="currency" maxlength="3" />
            </div>
            <div class="field field--full">
              <label for="description">Description</label>
              <input id="description" formControlName="description" placeholder="Monthly rent settlement" />
            </div>
          </div>

          <div class="row-between" style="margin-top: 14px;">
            <p class="hint" style="max-width: 620px;">
              Same-bank transfers credit the target immediately once clearing completes. Try
              <code>5550001111</code> · <code>BANK999</code> for an external beneficiary, or a target
              ending in <code>0000</code> to force a clearing rejection and a compensation.
            </p>
            <button type="submit" class="btn btn--primary" [disabled]="creating()">
              {{ creating() ? 'Initiating…' : 'Initiate transfer' }}
            </button>
          </div>
        </form>
      </section>

      <div class="split">
        <section class="card">
          <div class="card__head">
            <span class="card__title">Transfers</span>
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
              <div class="loading-row"><span class="spinner"></span> Loading transfers…</div>
            } @else if ((pageData()?.content ?? []).length === 0) {
              <div class="empty">
                <strong>No transfers in this view</strong>
                Initiate a transfer above or switch the status filter.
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
                    @for (transfer of pageData()?.content ?? []; track transfer.id) {
                      <tr
                        class="is-clickable"
                        [class.is-selected]="selected()?.id === transfer.id"
                        (click)="select(transfer)"
                      >
                        <td class="mono">{{ transfer.reference }}</td>
                        <td>
                          <div class="strong">{{ transfer.beneficiaryName }}</div>
                          <div class="small muted">
                            {{ transfer.sourceAccountNumber }} → {{ transfer.targetAccountNumber }}
                          </div>
                        </td>
                        <td class="right money">
                          {{ transfer.amount | number: '1.2-2' }} {{ transfer.currency }}
                        </td>
                        <td>
                          <span [class]="'badge badge--' + tone(transfer.status)">{{ transfer.status }}</span>
                        </td>
                        <td class="small muted nowrap">{{ transfer.createdAt | date: 'dd MMM HH:mm' }}</td>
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
          @if (selected(); as transfer) {
            <div class="card__head">
              <span class="card__title">SAGA detail</span>
              <button type="button" class="link-btn" (click)="refreshDetail()">Refresh status</button>
            </div>
            <div class="card__body">
              <div class="row-between" style="margin-bottom: 12px;">
                <span class="mono strong">{{ transfer.reference }}</span>
                <span [class]="'badge badge--' + tone(transfer.status)">{{ transfer.status }}</span>
              </div>

              <div class="saga">
                @for (step of sagaSteps(); track step.label) {
                  <div [class]="'saga__step ' + step.state">
                    <b>{{ step.label }}</b>
                    {{ step.detail }}
                  </div>
                }
              </div>

              @if (transfer.failureReason) {
                <div class="alert alert--bad" style="margin-top: 16px;">
                  {{ transfer.failureReason }}
                </div>
              }

              <div class="divider" style="margin: 16px 0;"></div>

              <div class="detail-list">
                <div class="detail-row">
                  <dt>Beneficiary</dt>
                  <dd>{{ transfer.beneficiaryName }}</dd>
                </div>
                <div class="detail-row">
                  <dt>Amount</dt>
                  <dd class="money">
                    {{ transfer.amount | number: '1.2-2' }} {{ transfer.currency }}
                  </dd>
                </div>
                <div class="detail-row">
                  <dt>Route</dt>
                  <dd class="small">
                    {{ transfer.sourceAccountNumber }} → {{ transfer.targetBankCode }}
                    {{ transfer.targetAccountNumber }}
                  </dd>
                </div>
                <div class="detail-row">
                  <dt>Clearing ref</dt>
                  <dd class="mono small">{{ transfer.externalReference || '—' }}</dd>
                </div>
                <div class="detail-row">
                  <dt>Created</dt>
                  <dd class="small">{{ transfer.createdAt | date: 'dd MMM yyyy, HH:mm:ss' }}</dd>
                </div>
                <div class="detail-row">
                  <dt>Updated</dt>
                  <dd class="small">{{ transfer.updatedAt | date: 'dd MMM yyyy, HH:mm:ss' }}</dd>
                </div>
              </div>

              <div class="divider" style="margin: 16px 0;"></div>

              <div class="section-title" style="margin-bottom: 8px;">Payment service view</div>
              @if (paymentLoading()) {
                <div class="loading-row" style="padding: 14px;"><span class="spinner"></span></div>
              } @else {
                @if (paymentStatus(); as view) {
                  @if (!view.available) {
                    <div class="alert alert--info">
                      Payment lookup degraded: {{ view.message || 'payment-service is unavailable' }}.
                    </div>
                  } @else {
                    @if (view.payment; as payment) {
                      <div class="detail-list">
                        <div class="detail-row">
                          <dt>Status</dt>
                          <dd>
                            <span [class]="'badge badge--' + tone(payment.status)">{{ payment.status }}</span>
                          </dd>
                        </div>
                        <div class="detail-row">
                          <dt>Attempts</dt>
                          <dd>{{ payment.attempts }}</dd>
                        </div>
                        <div class="detail-row">
                          <dt>External ref</dt>
                          <dd class="mono small">{{ payment.externalReference || '—' }}</dd>
                        </div>
                        @if (payment.failureReason) {
                          <div class="detail-row">
                            <dt>Failure</dt>
                            <dd class="small">{{ payment.failureReason }}</dd>
                          </div>
                        }
                      </div>
                    } @else {
                      <p class="hint">{{ view.message || 'No payment record yet for this transfer.' }}</p>
                    }
                  }
                }
              }
            </div>
          } @else {
            <div class="empty">
              <strong>Select a transfer</strong>
              The SAGA timeline, compensation status and clearing reference appear here.
            </div>
          }
        </section>
      </div>
    </div>
  `
})
export class TransfersComponent implements OnInit {
  private readonly fb = inject(NonNullableFormBuilder);
  private readonly api = inject(ApiService);
  private readonly notifications = inject(NotificationService);

  readonly loading = signal(false);
  readonly creating = signal(false);
  readonly error = signal<string | null>(null);
  readonly pageData = signal<PageResponse<Transfer> | null>(null);
  readonly page = signal(0);
  readonly size = 10;
  readonly status = signal<TransferStatus | ''>('');

  readonly selected = signal<Transfer | null>(null);
  readonly paymentStatus = signal<PaymentQueryResult | null>(null);
  readonly paymentLoading = signal(false);

  readonly filters: { label: string; value: TransferStatus | '' }[] = [
    { label: 'All', value: '' },
    { label: 'Initiated', value: 'INITIATED' },
    { label: 'Debited', value: 'DEBITED' },
    { label: 'Completed', value: 'COMPLETED' },
    { label: 'Compensating', value: 'COMPENSATING' },
    { label: 'Compensated', value: 'COMPENSATED' },
    { label: 'Failed', value: 'FAILED' }
  ];

  readonly form = this.fb.group({
    sourceAccountNumber: ['1000000001', [Validators.required, Validators.pattern(/^[0-9]{10,20}$/)]],
    targetAccountNumber: ['1000000002', [Validators.required, Validators.pattern(/^[0-9]{10,20}$/)]],
    targetBankCode: ['BANK001', [Validators.required, Validators.pattern(/^[A-Z0-9]{3,11}$/)]],
    beneficiaryName: ['Diya Nair', [Validators.required, Validators.minLength(2)]],
    amount: [250, [Validators.required, Validators.min(0.01)]],
    currency: ['INR', [Validators.required, Validators.pattern(/^[A-Z]{3}$/)]],
    description: ['Monthly rent settlement']
  });

  readonly sagaSteps = computed<SagaStep[]>(() => {
    const status = this.selected()?.status ?? 'INITIATED';
    const debited = ['DEBITED', 'COMPLETED', 'COMPENSATING', 'COMPENSATED'].includes(status);
    const cleared = status === 'COMPLETED';
    const compensating = ['COMPENSATING', 'COMPENSATED', 'FAILED'].includes(status);
    const compensated = status === 'COMPENSATED';

    return [
      {
        label: 'Debit',
        detail: 'Source account',
        state: debited ? 'is-done' : status === 'FAILED' ? 'is-bad' : 'is-current'
      },
      { label: 'Event', detail: 'FUNDS_DEBITED', state: debited ? 'is-done' : '' },
      {
        label: 'Clearing',
        detail: 'External house',
        state: cleared ? 'is-done' : compensating ? 'is-bad' : debited ? 'is-current' : ''
      },
      { label: 'Settled', detail: 'PAYMENT_COMPLETED', state: cleared ? 'is-done' : '' },
      {
        label: 'Compensate',
        detail: 'Credit back source',
        state: compensated
          ? 'is-done'
          : status === 'COMPENSATING'
            ? 'is-current'
            : status === 'FAILED'
              ? 'is-bad'
              : ''
      }
    ];
  });

  ngOnInit(): void {
    this.load(0);
  }

  tone(status: string): string {
    return statusTone(status);
  }

  changeFilter(value: TransferStatus | ''): void {
    this.status.set(value);
    this.load(0);
  }

  load(page: number): void {
    if (page < 0) {
      return;
    }
    this.loading.set(true);
    this.error.set(null);

    this.api.transfers(this.status(), undefined, page, this.size).subscribe({
      next: (response) => {
        this.pageData.set(response);
        this.page.set(page);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        this.loading.set(false);
        this.error.set(apiErrorMessage(err));
      }
    });
  }

  submit(): void {
    if (this.creating()) {
      return;
    }
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    const value = this.form.getRawValue();
    const request: CreateTransferRequest = {
      sourceAccountNumber: value.sourceAccountNumber.trim(),
      targetAccountNumber: value.targetAccountNumber.trim(),
      targetBankCode: value.targetBankCode.trim().toUpperCase(),
      beneficiaryName: value.beneficiaryName.trim(),
      amount: Number(value.amount),
      currency: value.currency.trim().toUpperCase(),
      description: value.description.trim() || null
    };

    this.creating.set(true);
    this.api.createTransfer(request, this.newIdempotencyKey()).subscribe({
      next: (transfer) => {
        this.creating.set(false);
        this.notifications.ok(
          `Transfer ${transfer.reference} initiated — funds debited, awaiting clearing.`
        );
        this.selected.set(transfer);
        this.load(0);
        this.loadPayment(transfer.id);
      },
      error: (err: unknown) => {
        this.creating.set(false);
        this.notifications.error(apiErrorMessage(err));
      }
    });
  }

  select(transfer: Transfer): void {
    this.selected.set(transfer);
    this.refreshDetail();
  }

  refreshDetail(): void {
    const transfer = this.selected();
    if (!transfer) {
      return;
    }

    this.api.transfer(transfer.id).subscribe({
      next: (fresh) => this.selected.set(fresh),
      error: () => undefined
    });
    this.loadPayment(transfer.id);
  }

  private loadPayment(transferId: string): void {
    this.paymentLoading.set(true);
    this.api.transferPayment(transferId).subscribe({
      next: (result) => {
        this.paymentStatus.set(result);
        this.paymentLoading.set(false);
      },
      error: (err: unknown) => {
        this.paymentLoading.set(false);
        this.paymentStatus.set({
          payment: null,
          available: false,
          message: apiErrorMessage(err)
        });
      }
    });
  }

  private newIdempotencyKey(): string {
    const cryptoRef = globalThis.crypto;
    if (cryptoRef && typeof cryptoRef.randomUUID === 'function') {
      return cryptoRef.randomUUID();
    }
    return `trf-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  }
}
