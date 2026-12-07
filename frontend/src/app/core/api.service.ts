import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import {
  Account,
  AccountStatus,
  AccountTransaction,
  CreateTransferRequest,
  Customer,
  CustomerRequest,
  MoneyMovementRequest,
  OpenAccountRequest,
  PageResponse,
  Payment,
  PaymentQueryResult,
  PaymentStats,
  PaymentStatus,
  Transfer,
  TransferStatus,
  UserProfile
} from './models';

function buildParams(
  values: Record<string, string | number | boolean | null | undefined>
): HttpParams {
  let params = new HttpParams();
  for (const [key, value] of Object.entries(values)) {
    if (value !== null && value !== undefined && value !== '') {
      params = params.set(key, String(value));
    }
  }
  return params;
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  me(): Observable<UserProfile> {
    return this.http.get<UserProfile>('/api/auth/me');
  }

  // ----- customers -------------------------------------------------------
  customers(query = '', page = 0, size = 20): Observable<PageResponse<Customer>> {
    return this.http.get<PageResponse<Customer>>('/api/customers', {
      params: buildParams({ query, page, size })
    });
  }

  customer(id: string): Observable<Customer> {
    return this.http.get<Customer>(`/api/customers/${id}`);
  }

  createCustomer(request: CustomerRequest): Observable<Customer> {
    return this.http.post<Customer>('/api/customers', request);
  }

  updateCustomer(id: string, request: CustomerRequest): Observable<Customer> {
    return this.http.put<Customer>(`/api/customers/${id}`, request);
  }

  changeCustomerStatus(id: string, active: boolean): Observable<Customer> {
    return this.http.patch<Customer>(`/api/customers/${id}/status`, null, {
      params: buildParams({ active })
    });
  }

  // ----- accounts --------------------------------------------------------
  accounts(customerId?: string, page = 0, size = 20): Observable<PageResponse<Account>> {
    return this.http.get<PageResponse<Account>>('/api/accounts', {
      params: buildParams({ customerId, page, size })
    });
  }

  account(accountNumber: string): Observable<Account> {
    return this.http.get<Account>(`/api/accounts/${accountNumber}`);
  }

  openAccount(request: OpenAccountRequest): Observable<Account> {
    return this.http.post<Account>('/api/accounts', request);
  }

  deposit(accountNumber: string, request: MoneyMovementRequest): Observable<Account> {
    return this.http.post<Account>(`/api/accounts/${accountNumber}/deposit`, request);
  }

  withdraw(accountNumber: string, request: MoneyMovementRequest): Observable<Account> {
    return this.http.post<Account>(`/api/accounts/${accountNumber}/withdraw`, request);
  }

  accountTransactions(
    accountNumber: string,
    page = 0,
    size = 20
  ): Observable<PageResponse<AccountTransaction>> {
    return this.http.get<PageResponse<AccountTransaction>>(
      `/api/accounts/${accountNumber}/transactions`,
      { params: buildParams({ page, size }) }
    );
  }

  changeAccountStatus(accountNumber: string, status: AccountStatus): Observable<Account> {
    return this.http.patch<Account>(`/api/accounts/${accountNumber}/status`, null, {
      params: buildParams({ status })
    });
  }

  // ----- transfers -------------------------------------------------------
  createTransfer(request: CreateTransferRequest, idempotencyKey: string): Observable<Transfer> {
    return this.http.post<Transfer>('/api/transfers', request, {
      headers: { 'Idempotency-Key': idempotencyKey }
    });
  }

  transfers(
    status?: TransferStatus | '',
    accountNumber?: string,
    page = 0,
    size = 20
  ): Observable<PageResponse<Transfer>> {
    return this.http.get<PageResponse<Transfer>>('/api/transfers', {
      params: buildParams({ status, accountNumber, page, size })
    });
  }

  transfer(id: string): Observable<Transfer> {
    return this.http.get<Transfer>(`/api/transfers/${id}`);
  }

  transferPayment(id: string): Observable<PaymentQueryResult> {
    return this.http.get<PaymentQueryResult>(`/api/transfers/${id}/payment`);
  }

  // ----- payments --------------------------------------------------------
  payments(status?: PaymentStatus | '', page = 0, size = 20): Observable<PageResponse<Payment>> {
    return this.http.get<PageResponse<Payment>>('/api/payments', {
      params: buildParams({ status, page, size })
    });
  }

  payment(id: string): Observable<Payment> {
    return this.http.get<Payment>(`/api/payments/${id}`);
  }

  paymentByTransfer(transferId: string): Observable<Payment> {
    return this.http.get<Payment>(`/api/payments/by-transfer/${transferId}`);
  }

  paymentStats(): Observable<PaymentStats> {
    return this.http.get<PaymentStats>('/api/payments/stats');
  }
}
