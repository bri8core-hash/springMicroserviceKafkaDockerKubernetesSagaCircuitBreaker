import { DatePipe, DecimalPipe, TitleCasePipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { ApiService } from '../core/api.service';
import { AuthService } from '../core/auth.service';
import { apiErrorMessage, statusTone } from '../core/format';
import {
  Account,
  AccountStatus,
  AccountTransaction,
  AccountType,
  Customer,
  OpenAccountRequest,
  PageResponse
} from '../core/models';
import { NotificationService } from '../core/notification.service';

@Component({
  selector: 'app-accounts',
  standalone: true,
  imports: [ReactiveFormsModule, DecimalPipe, DatePipe, TitleCasePipe],
  template: `
    <div class="page">
      <div class="page-head">
        <div>
          <div class="eyebrow">Ledger</div>
          <h1>Accounts</h1>
          <p>Open accounts, post deposits and withdrawals and audit the transaction ledger.</p>
        </div>
        <button type="button" class="btn btn--primary" (click)="toggleOpenForm()">
          + Open account
        </button>
      </div>

      @if (error()) {
        <div class="alert alert--bad">{{ error() }}</div>
      }

      @if (showOpenForm()) {
        <section class="card">
          <div class="card__head">
            <span class="card__title">Open a new account</span>
            <button type="button" class="link-btn" (click)="showOpenForm.set(false)">Close</button>
          </div>
          <form class="card__body" [formGroup]="openForm" (ngSubmit)="openAccount()">
            <div class="form-grid form-grid--3">
              <div class="field field--full">
                <label for="customerId">Customer</label>
                <select id="customerId" formControlName="customerId">
                  <option value="">Select a customer…</option>
                  @for (customer of customers(); track customer.id) {
                    <option [value]="customer.id">
                      {{ customer.fullName }} · {{ customer.customerNumber }}
                    </option>
                  }
                </select>
                @if (openForm.controls.customerId.touched && openForm.controls.customerId.invalid) {
                  <span class="hint">Choose the account holder.</span>
                }
              </div>
              <div class="field">
                <label for="accountType">Account type</label>
                <select id="accountType" formControlName="accountType">
                  <option value="SAVINGS">Savings</option>
                  <option value="CURRENT">Current</option>
                </select>
              </div>
              <div class="field">
                <label for="currency">Currency</label>
                <input id="currency" formControlName="currency" maxlength="3" />
              </div>
              <div class="field">
                <label for="openingDeposit">Opening deposit</label>
                <input id="openingDeposit" type="number" min="0" step="0.01" formControlName="openingDeposit" />
              </div>
              <div class="field">
                <label for="dailyTransferLimit">Daily transfer limit</label>
                <input id="dailyTransferLimit" type="number" min="1" step="0.01" formControlName="dailyTransferLimit" />
              </div>
            </div>
            <div class="form-actions">
              <button type="button" class="btn" (click)="showOpenForm.set(false)">Cancel</button>
              <button type="submit" class="btn btn--primary" [disabled]="saving()">
                {{ saving() ? 'Opening…' : 'Open account' }}
              </button>
            </div>
          </form>
        </section>
      }

      <div class="split">
        <section class="card">
          <div class="card__head">
            <span class="card__title">Account register</span>
            <span class="small muted">{{ accounts()?.totalElements ?? 0 }} accounts</span>
          </div>
          <div class="card__body card__body--flush">
            @if (loading()) {
              <div class="loading-row"><span class="spinner"></span> Loading accounts…</div>
            } @else if ((accounts()?.content ?? []).length === 0) {
              <div class="empty">
                <strong>No accounts yet</strong>
                Open an account to start posting transactions.
              </div>
            } @else {
              <div class="table-wrap">
                <table class="table">
                  <thead>
                    <tr>
                      <th>Account</th>
                      <th>Customer</th>
                      <th class="right">Balance</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    @for (account of accounts()?.content ?? []; track account.id) {
                      <tr
                        class="is-clickable"
                        [class.is-selected]="selected()?.accountNumber === account.accountNumber"
                        (click)="select(account)"
                      >
                        <td>
                          <div class="mono strong">{{ account.accountNumber }}</div>
                          <div class="small muted">{{ account.accountType | titlecase }}</div>
                        </td>
                        <td>{{ account.customerName }}</td>
                        <td class="right money">
                          {{ account.balance | number: '1.2-2' }} {{ account.currency }}
                        </td>
                        <td>
                          <span [class]="'badge badge--' + tone(account.status)">
                            {{ account.status }}
                          </span>
                        </td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>

              <div class="pagination">
                <span>Page {{ (accounts()?.page ?? 0) + 1 }} of {{ (accounts()?.totalPages ?? 0) || 1 }}</span>
                <div class="pagination__buttons">
                  <button type="button" class="btn btn--sm" (click)="loadAccounts(page() - 1)" [disabled]="page() === 0">
                    Previous
                  </button>
                  <button
                    type="button"
                    class="btn btn--sm"
                    (click)="loadAccounts(page() + 1)"
                    [disabled]="page() + 1 >= (accounts()?.totalPages ?? 1)"
                  >
                    Next
                  </button>
                </div>
              </div>
            }
          </div>
        </section>

        <section class="card">
          @if (selected(); as account) {
            <div class="card__head">
              <span class="card__title">Account {{ account.accountNumber }}</span>
              <button type="button" class="link-btn" (click)="clearSelection()">Clear</button>
            </div>
            <div class="card__body">
              <div class="detail-list">
                <div class="detail-row">
                  <dt>Holder</dt>
                  <dd class="strong">{{ account.customerName }}</dd>
                </div>
                <div class="detail-row">
                  <dt>Balance</dt>
                  <dd class="money">
                    {{ account.balance | number: '1.2-2' }} {{ account.currency }}
                  </dd>
                </div>
                <div class="detail-row">
                  <dt>Daily limit</dt>
                  <dd class="money">{{ account.dailyTransferLimit | number: '1.2-2' }}</dd>
                </div>
                <div class="detail-row">
                  <dt>Status</dt>
                  <dd>
                    <span [class]="'badge badge--' + tone(account.status)">
                      {{ account.status }}
                    </span>
                  </dd>
                </div>
                <div class="detail-row">
                  <dt>Opened</dt>
                  <dd class="small">{{ account.openedAt | date: 'dd MMM yyyy, HH:mm' }}</dd>
                </div>
              </div>

              <div class="divider" style="margin: 14px 0;"></div>

              <div class="tabs" style="margin-bottom: 14px;">
                <button
                  type="button"
                  class="tab"
                  [class.is-active]="movementMode() === 'deposit'"
                  (click)="movementMode.set('deposit')"
                >
                  Deposit
                </button>
                <button
                  type="button"
                  class="tab"
                  [class.is-active]="movementMode() === 'withdraw'"
                  (click)="movementMode.set('withdraw')"
                >
                  Withdraw
                </button>
              </div>

              <form [formGroup]="movementForm" (ngSubmit)="submitMovement()" class="stack">
                <div class="field">
                  <label for="amount">Amount ({{ account.currency }})</label>
                  <input id="amount" type="number" min="0.01" step="0.01" formControlName="amount" />
                  @if (movementForm.controls.amount.touched && movementForm.controls.amount.invalid) {
                    <span class="hint">Enter an amount greater than zero.</span>
                  }
                </div>
                <div class="field">
                  <label for="description">Description</label>
                  <input id="description" formControlName="description" placeholder="Cash deposit at branch" />
                </div>
                <button type="submit" class="btn btn--primary btn--block" [disabled]="posting()">
                  {{ posting() ? 'Posting…' : movementMode() === 'deposit' ? 'Post deposit' : 'Post withdrawal' }}
                </button>
              </form>

              @if (auth.hasRole('MANAGER', 'ADMIN')) {
                <div class="divider" style="margin: 14px 0;"></div>
                <div class="toolbar">
                  @if (account.status === 'ACTIVE') {
                    <button type="button" class="btn btn--sm" (click)="changeStatus('FROZEN')">Freeze</button>
                  }
                  @if (account.status === 'FROZEN') {
                    <button type="button" class="btn btn--sm" (click)="changeStatus('ACTIVE')">Reactivate</button>
                  }
                  @if (account.status !== 'CLOSED') {
                    <button type="button" class="btn btn--sm btn--danger" (click)="changeStatus('CLOSED')">Close</button>
                  }
                </div>
              }
            </div>
          } @else {
            <div class="empty">
              <strong>Select an account</strong>
              Choose a row in the register to view details and post transactions.
            </div>
          }
        </section>
      </div>

      @if (selected(); as account) {
        <section class="card">
          <div class="card__head">
            <span class="card__title">Transaction ledger · {{ account.accountNumber }}</span>
            <button type="button" class="link-btn" (click)="loadTransactions(txPage())">Refresh</button>
          </div>
          <div class="card__body card__body--flush">
            @if (transactionsLoading()) {
              <div class="loading-row"><span class="spinner"></span> Loading ledger…</div>
            } @else if ((transactions()?.content ?? []).length === 0) {
              <div class="empty">
                <strong>No transactions yet</strong>
                Deposits, withdrawals and transfer debits will appear here.
              </div>
            } @else {
              <div class="table-wrap">
                <table class="table">
                  <thead>
                    <tr>
                      <th>Type</th>
                      <th>Reference</th>
                      <th>Description</th>
                      <th class="right">Amount</th>
                      <th class="right">Balance after</th>
                      <th>When</th>
                    </tr>
                  </thead>
                  <tbody>
                    @for (tx of transactions()?.content ?? []; track tx.id) {
                      <tr>
                        <td class="nowrap">{{ tx.type | titlecase }}</td>
                        <td class="mono small">{{ tx.reference }}</td>
                        <td class="small">{{ tx.description || '—' }}</td>
                        <td class="right money" [style.color]="tx.amount < 0 ? 'var(--bad)' : 'var(--ok)'">
                          {{ tx.amount | number: '1.2-2' }}
                        </td>
                        <td class="right money">{{ tx.balanceAfter | number: '1.2-2' }}</td>
                        <td class="small muted nowrap">{{ tx.createdAt | date: 'dd MMM HH:mm' }}</td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
              <div class="pagination">
                <span>Page {{ (transactions()?.page ?? 0) + 1 }} of {{ (transactions()?.totalPages ?? 0) || 1 }}</span>
                <div class="pagination__buttons">
                  <button
                    type="button"
                    class="btn btn--sm"
                    (click)="loadTransactions(txPage() - 1)"
                    [disabled]="txPage() === 0"
                  >
                    Previous
                  </button>
                  <button
                    type="button"
                    class="btn btn--sm"
                    (click)="loadTransactions(txPage() + 1)"
                    [disabled]="txPage() + 1 >= (transactions()?.totalPages ?? 1)"
                  >
                    Next
                  </button>
                </div>
              </div>
            }
          </div>
        </section>
      }
    </div>
  `
})
export class AccountsComponent implements OnInit {
  private readonly fb = inject(NonNullableFormBuilder);
  private readonly api = inject(ApiService);
  private readonly notifications = inject(NotificationService);

  readonly auth = inject(AuthService);

  readonly loading = signal(false);
  readonly saving = signal(false);
  readonly posting = signal(false);
  readonly error = signal<string | null>(null);

  readonly accounts = signal<PageResponse<Account> | null>(null);
  readonly page = signal(0);
  readonly size = 10;
  readonly customers = signal<Customer[]>([]);

  readonly selected = signal<Account | null>(null);
  readonly transactions = signal<PageResponse<AccountTransaction> | null>(null);
  readonly transactionsLoading = signal(false);
  readonly txPage = signal(0);

  readonly showOpenForm = signal(false);
  readonly movementMode = signal<'deposit' | 'withdraw'>('deposit');

  readonly openForm = this.fb.group({
    customerId: ['', [Validators.required]],
    accountType: ['SAVINGS' as AccountType, [Validators.required]],
    currency: ['INR', [Validators.required, Validators.pattern(/^[A-Z]{3}$/)]],
    openingDeposit: [1000, [Validators.required, Validators.min(0)]],
    dailyTransferLimit: [50000, [Validators.required, Validators.min(1)]]
  });

  readonly movementForm = this.fb.group({
    amount: [100, [Validators.required, Validators.min(0.01)]],
    description: ['Branch counter transaction']
  });

  ngOnInit(): void {
    this.loadAccounts(0);
    this.loadCustomers();
  }

  tone(status: string): string {
    return statusTone(status);
  }

  loadAccounts(page: number): void {
    if (page < 0) {
      return;
    }
    this.loading.set(true);
    this.error.set(null);

    this.api.accounts(undefined, page, this.size).subscribe({
      next: (response) => {
        this.accounts.set(response);
        this.page.set(page);
        this.loading.set(false);
        const selected = this.selected();
        if (selected) {
          const refreshed = response.content.find(
            (item) => item.accountNumber === selected.accountNumber
          );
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

  loadCustomers(): void {
    this.api.customers('', 0, 100).subscribe({
      next: (response) => this.customers.set(response.content),
      error: () => this.customers.set([])
    });
  }

  toggleOpenForm(): void {
    this.showOpenForm.set(!this.showOpenForm());
    if (this.showOpenForm()) {
      this.loadCustomers();
    }
  }

  select(account: Account): void {
    this.selected.set(account);
    this.movementMode.set('deposit');
    this.loadTransactions(0);
  }

  clearSelection(): void {
    this.selected.set(null);
    this.transactions.set(null);
  }

  loadTransactions(page: number): void {
    const account = this.selected();
    if (!account || page < 0) {
      return;
    }
    this.transactionsLoading.set(true);
    this.txPage.set(page);

    this.api.accountTransactions(account.accountNumber, page, this.size).subscribe({
      next: (response) => {
        this.transactions.set(response);
        this.transactionsLoading.set(false);
      },
      error: (err: unknown) => {
        this.transactionsLoading.set(false);
        this.notifications.error(apiErrorMessage(err));
      }
    });
  }

  openAccount(): void {
    if (this.saving()) {
      return;
    }
    if (this.openForm.invalid) {
      this.openForm.markAllAsTouched();
      return;
    }

    const value = this.openForm.getRawValue();
    const request: OpenAccountRequest = {
      customerId: value.customerId,
      accountType: value.accountType,
      currency: value.currency.trim().toUpperCase(),
      openingDeposit: Number(value.openingDeposit),
      dailyTransferLimit: Number(value.dailyTransferLimit)
    };

    this.saving.set(true);
    this.api.openAccount(request).subscribe({
      next: (account) => {
        this.saving.set(false);
        this.showOpenForm.set(false);
        this.notifications.ok(`Account ${account.accountNumber} opened for ${account.customerName}.`);
        this.selected.set(account);
        this.loadAccounts(0);
        this.loadTransactions(0);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notifications.error(apiErrorMessage(err));
      }
    });
  }

  submitMovement(): void {
    const account = this.selected();
    if (!account || this.posting()) {
      return;
    }
    if (this.movementForm.invalid) {
      this.movementForm.markAllAsTouched();
      return;
    }

    const value = this.movementForm.getRawValue();
    const request = {
      amount: Number(value.amount),
      description: value.description.trim() || null
    };
    const call =
      this.movementMode() === 'deposit'
        ? this.api.deposit(account.accountNumber, request)
        : this.api.withdraw(account.accountNumber, request);

    this.posting.set(true);
    call.subscribe({
      next: (updated) => {
        this.posting.set(false);
        this.selected.set(updated);
        this.notifications.ok(
          `${this.movementMode() === 'deposit' ? 'Deposit' : 'Withdrawal'} posted on ${updated.accountNumber}.`
        );
        this.loadTransactions(0);
        this.loadAccounts(this.page());
      },
      error: (err: unknown) => {
        this.posting.set(false);
        this.notifications.error(apiErrorMessage(err));
      }
    });
  }

  changeStatus(status: AccountStatus): void {
    const account = this.selected();
    if (!account) {
      return;
    }
    this.api.changeAccountStatus(account.accountNumber, status).subscribe({
      next: (updated) => {
        this.selected.set(updated);
        this.notifications.ok(`Account ${updated.accountNumber} is now ${updated.status.toLowerCase()}.`);
        this.loadAccounts(this.page());
      },
      error: (err: unknown) => this.notifications.error(apiErrorMessage(err))
    });
  }
}
