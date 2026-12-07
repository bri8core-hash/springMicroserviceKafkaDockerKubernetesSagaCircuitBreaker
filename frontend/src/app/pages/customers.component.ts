import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { ApiService } from '../core/api.service';
import { AuthService } from '../core/auth.service';
import { apiErrorMessage, initials, statusTone } from '../core/format';
import { Customer, CustomerRequest, PageResponse } from '../core/models';
import { NotificationService } from '../core/notification.service';

@Component({
  selector: 'app-customers',
  standalone: true,
  imports: [ReactiveFormsModule, DatePipe],
  template: `
    <div class="page">
      <div class="page-head">
        <div>
          <div class="eyebrow">KYC &amp; onboarding</div>
          <h1>Customers</h1>
          <p>Search the customer book, capture new profiles and manage account eligibility.</p>
        </div>
        <button type="button" class="btn btn--primary" (click)="openCreate()">
          + New customer
        </button>
      </div>

      @if (error()) {
        <div class="alert alert--bad">{{ error() }}</div>
      }

      @if (showForm()) {
        <section class="card">
          <div class="card__head">
            <span class="card__title">{{ editing() ? 'Edit customer' : 'Create customer' }}</span>
            <button type="button" class="link-btn" (click)="closeForm()">Close</button>
          </div>
          <form class="card__body" [formGroup]="form" (ngSubmit)="save()">
            <div class="form-grid">
              <div class="field">
                <label for="firstName">First name</label>
                <input id="firstName" formControlName="firstName" placeholder="Aarav" />
                @if (form.controls.firstName.touched && form.controls.firstName.invalid) {
                  <span class="hint">Enter at least 2 characters.</span>
                }
              </div>
              <div class="field">
                <label for="lastName">Last name</label>
                <input id="lastName" formControlName="lastName" placeholder="Mehta" />
                @if (form.controls.lastName.touched && form.controls.lastName.invalid) {
                  <span class="hint">Last name is required.</span>
                }
              </div>
              <div class="field">
                <label for="email">Email</label>
                <input id="email" type="email" formControlName="email" placeholder="aarav.mehta@example.com" />
                @if (form.controls.email.touched && form.controls.email.invalid) {
                  <span class="hint">Enter a valid email address.</span>
                }
              </div>
              <div class="field">
                <label for="phone">Phone</label>
                <input id="phone" formControlName="phone" placeholder="+91 98200 12345" />
                @if (form.controls.phone.touched && form.controls.phone.invalid) {
                  <span class="hint">7 to 20 digits, spaces, + or - allowed.</span>
                }
              </div>
              <div class="field">
                <label for="nationalId">National ID (optional)</label>
                <input id="nationalId" formControlName="nationalId" placeholder="PAN / Aadhaar reference" />
              </div>
              <div class="field">
                <label for="dateOfBirth">Date of birth (optional)</label>
                <input id="dateOfBirth" type="date" formControlName="dateOfBirth" />
              </div>
              <div class="field field--full">
                <label for="addressLine">Address (optional)</label>
                <input id="addressLine" formControlName="addressLine" placeholder="12 Marine Drive, Mumbai" />
              </div>
            </div>
            <div class="form-actions">
              <button type="button" class="btn" (click)="closeForm()">Cancel</button>
              <button type="submit" class="btn btn--primary" [disabled]="saving()">
                {{ saving() ? 'Saving…' : editing() ? 'Save changes' : 'Create customer' }}
              </button>
            </div>
          </form>
        </section>
      }

      <section class="card">
        <div class="card__head">
          <span class="card__title">Customer book</span>
          <span class="small muted">{{ pageData()?.totalElements ?? 0 }} records</span>
        </div>
        <div class="card__body">
          <div class="toolbar">
            <div class="search">
              <input
                type="search"
                placeholder="Search by name, email, phone or customer number…"
                [value]="query()"
                (input)="onQuery($event)"
                (keydown.enter)="search()"
              />
            </div>
            <button type="button" class="btn" (click)="search()" [disabled]="loading()">Search</button>
            <button type="button" class="btn btn--ghost" (click)="clearSearch()">Clear</button>
          </div>
        </div>
        <div class="card__body card__body--flush">
          @if (loading()) {
            <div class="loading-row"><span class="spinner"></span> Loading customers…</div>
          } @else if ((pageData()?.content ?? []).length === 0) {
            <div class="empty">
              <strong>No customers matched</strong>
              Adjust the search term or onboard a new customer.
            </div>
          } @else {
            <div class="table-wrap">
              <table class="table">
                <thead>
                  <tr>
                    <th>Customer</th>
                    <th>Number</th>
                    <th>Phone</th>
                    <th>Status</th>
                    <th>Onboarded</th>
                    <th class="right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  @for (customer of pageData()?.content ?? []; track customer.id) {
                    <tr>
                      <td>
                        <div style="display: flex; align-items: center; gap: 10px;">
                          <div class="avatar">{{ initials(customer.fullName) }}</div>
                          <div>
                            <div class="strong">{{ customer.fullName }}</div>
                            <div class="small muted">{{ customer.email }}</div>
                          </div>
                        </div>
                      </td>
                      <td class="mono">{{ customer.customerNumber }}</td>
                      <td class="nowrap">{{ customer.phone }}</td>
                      <td>
                        <span [class]="'badge badge--' + tone(customer.status)">
                          {{ customer.status }}
                        </span>
                      </td>
                      <td class="small muted nowrap">{{ customer.createdAt | date: 'dd MMM yyyy' }}</td>
                      <td class="right nowrap">
                        <button type="button" class="btn btn--sm btn--ghost" (click)="openEdit(customer)">
                          Edit
                        </button>
                        @if (auth.hasRole('MANAGER', 'ADMIN')) {
                          <button
                            type="button"
                            class="btn btn--sm"
                            [class.btn--danger]="customer.status === 'ACTIVE'"
                            (click)="toggleStatus(customer)"
                          >
                            {{ customer.status === 'ACTIVE' ? 'Block' : 'Activate' }}
                          </button>
                        }
                      </td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>

            <div class="pagination">
              <span>
                Page {{ (pageData()?.page ?? 0) + 1 }} of
                {{ (pageData()?.totalPages ?? 0) || 1 }}
              </span>
              <div class="pagination__buttons">
                <button
                  type="button"
                  class="btn btn--sm"
                  (click)="load(page() - 1)"
                  [disabled]="page() === 0 || loading()"
                >
                  Previous
                </button>
                <button
                  type="button"
                  class="btn btn--sm"
                  (click)="load(page() + 1)"
                  [disabled]="page() + 1 >= (pageData()?.totalPages ?? 1) || loading()"
                >
                  Next
                </button>
              </div>
            </div>
          }
        </div>
      </section>
    </div>
  `
})
export class CustomersComponent implements OnInit {
  private readonly fb = inject(NonNullableFormBuilder);
  private readonly api = inject(ApiService);
  private readonly notifications = inject(NotificationService);

  readonly auth = inject(AuthService);
  readonly initials = initials;

  readonly loading = signal(false);
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);
  readonly pageData = signal<PageResponse<Customer> | null>(null);
  readonly page = signal(0);
  readonly size = 10;
  readonly query = signal('');
  readonly showForm = signal(false);
  readonly editing = signal<Customer | null>(null);

  readonly form = this.fb.group({
    firstName: ['', [Validators.required, Validators.minLength(2)]],
    lastName: ['', [Validators.required, Validators.minLength(1)]],
    email: ['', [Validators.required, Validators.email]],
    phone: ['', [Validators.required, Validators.pattern(/^[0-9+ -]{7,20}$/)]],
    nationalId: [''],
    dateOfBirth: [''],
    addressLine: ['']
  });

  ngOnInit(): void {
    this.load(0);
  }

  tone(status: string): string {
    return statusTone(status);
  }

  onQuery(event: Event): void {
    this.query.set((event.target as HTMLInputElement).value);
  }

  search(): void {
    this.load(0);
  }

  clearSearch(): void {
    this.query.set('');
    this.load(0);
  }

  load(page: number): void {
    if (page < 0) {
      return;
    }
    this.loading.set(true);
    this.error.set(null);

    this.api.customers(this.query().trim(), page, this.size).subscribe({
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

  openCreate(): void {
    this.editing.set(null);
    this.form.reset({
      firstName: '',
      lastName: '',
      email: '',
      phone: '',
      nationalId: '',
      dateOfBirth: '',
      addressLine: ''
    });
    this.showForm.set(true);
  }

  openEdit(customer: Customer): void {
    this.editing.set(customer);
    this.form.reset({
      firstName: customer.firstName,
      lastName: customer.lastName,
      email: customer.email,
      phone: customer.phone,
      nationalId: customer.nationalId ?? '',
      dateOfBirth: customer.dateOfBirth ?? '',
      addressLine: customer.addressLine ?? ''
    });
    this.showForm.set(true);
  }

  closeForm(): void {
    this.showForm.set(false);
    this.editing.set(null);
  }

  save(): void {
    if (this.saving()) {
      return;
    }
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    const value = this.form.getRawValue();
    const request: CustomerRequest = {
      firstName: value.firstName.trim(),
      lastName: value.lastName.trim(),
      email: value.email.trim(),
      phone: value.phone.trim(),
      nationalId: value.nationalId.trim() || null,
      dateOfBirth: value.dateOfBirth || null,
      addressLine: value.addressLine.trim() || null
    };

    this.saving.set(true);
    const editing = this.editing();
    const call = editing
      ? this.api.updateCustomer(editing.id, request)
      : this.api.createCustomer(request);

    call.subscribe({
      next: (saved) => {
        this.saving.set(false);
        this.closeForm();
        this.notifications.ok(
          editing ? `Customer ${saved.fullName} updated.` : `Customer ${saved.fullName} created.`
        );
        this.load(editing ? this.page() : 0);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notifications.error(apiErrorMessage(err));
      }
    });
  }

  toggleStatus(customer: Customer): void {
    const activate = customer.status !== 'ACTIVE';
    this.api.changeCustomerStatus(customer.id, activate).subscribe({
      next: (updated) => {
        this.notifications.ok(
          `${updated.fullName} is now ${updated.status.toLowerCase()}.`
        );
        this.load(this.page());
      },
      error: (err: unknown) => this.notifications.error(apiErrorMessage(err))
    });
  }
}
