export type AccountStatus = 'ACTIVE' | 'FROZEN' | 'CLOSED';
export type AccountType = 'CURRENT' | 'SAVINGS';
export type CustomerStatus = 'ACTIVE' | 'BLOCKED' | 'CLOSED';
export type TransferStatus =
  | 'INITIATED'
  | 'DEBITED'
  | 'COMPLETED'
  | 'COMPENSATING'
  | 'COMPENSATED'
  | 'FAILED';
export type PaymentStatus = 'PENDING' | 'PROCESSING' | 'SUCCESS' | 'FAILED';
export type TransactionType =
  | 'DEPOSIT'
  | 'WITHDRAWAL'
  | 'TRANSFER_DEBIT'
  | 'TRANSFER_CREDIT'
  | 'REVERSAL_CREDIT';

export interface FieldErrorDetail {
  field: string;
  message: string;
  rejectedValue?: string | null;
}

export interface ApiError {
  timestamp: string;
  status: number;
  error: string;
  code: string;
  message: string;
  path: string;
  traceId?: string | null;
  correlationId?: string | null;
  fieldErrors?: FieldErrorDetail[];
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  accessToken: string;
  tokenType: string;
  expiresInSeconds: number;
  username: string;
  fullName: string;
  roles: string[];
  customerId?: string | null;
}

export interface UserProfile {
  username: string;
  fullName: string;
  roles: string[];
  customerId?: string | null;
  expiresAtEpochSeconds: number;
}

export interface PageResponse<T> {
  content: T[];
  page: number;
  size: number;
  totalElements: number;
  totalPages: number;
}

export interface Customer {
  id: string;
  customerNumber: string;
  fullName: string;
  firstName: string;
  lastName: string;
  email: string;
  phone: string;
  nationalId?: string | null;
  dateOfBirth?: string | null;
  addressLine?: string | null;
  status: CustomerStatus;
  createdAt: string;
}

export interface CustomerRequest {
  firstName: string;
  lastName: string;
  email: string;
  phone: string;
  nationalId?: string | null;
  dateOfBirth?: string | null;
  addressLine?: string | null;
}

export interface Account {
  id: string;
  accountNumber: string;
  customerId: string;
  customerName: string;
  accountType: AccountType;
  status: AccountStatus;
  currency: string;
  balance: number;
  dailyTransferLimit: number;
  openedAt: string;
}

export interface OpenAccountRequest {
  customerId: string;
  accountType: AccountType;
  currency: string;
  openingDeposit: number;
  dailyTransferLimit: number;
}

export interface MoneyMovementRequest {
  amount: number;
  description?: string | null;
}

export interface AccountTransaction {
  id: string;
  type: TransactionType;
  amount: number;
  balanceAfter: number;
  reference: string;
  description?: string | null;
  transferId?: string | null;
  createdAt: string;
}

export interface Transfer {
  id: string;
  reference: string;
  sourceAccountNumber: string;
  targetAccountNumber: string;
  targetBankCode: string;
  beneficiaryName: string;
  amount: number;
  currency: string;
  description?: string | null;
  status: TransferStatus;
  failureReason?: string | null;
  paymentId?: string | null;
  externalReference?: string | null;
  createdAt: string;
  updatedAt: string;
  completedAt?: string | null;
}

export interface CreateTransferRequest {
  sourceAccountNumber: string;
  targetAccountNumber: string;
  targetBankCode: string;
  beneficiaryName: string;
  amount: number;
  currency: string;
  description?: string | null;
}

export interface Payment {
  id: string;
  transferId: string;
  transferReference: string;
  sourceAccountNumber: string;
  targetAccountNumber: string;
  targetBankCode: string;
  beneficiaryName: string;
  amount: number;
  currency: string;
  status: PaymentStatus;
  attempts: number;
  nextAttemptAt?: string | null;
  externalReference?: string | null;
  failureReason?: string | null;
  createdAt: string;
  updatedAt: string;
  processedAt?: string | null;
}

export interface PaymentStats {
  total: number;
  pending: number;
  processing: number;
  success: number;
  failed: number;
}

export interface PaymentStatusView {
  paymentId: string;
  transferId: string;
  status: string;
  externalReference?: string | null;
  failureReason?: string | null;
  attempts: number;
  updatedAt?: string | null;
}

export interface PaymentQueryResult {
  payment: PaymentStatusView | null;
  available: boolean;
  message?: string | null;
}
