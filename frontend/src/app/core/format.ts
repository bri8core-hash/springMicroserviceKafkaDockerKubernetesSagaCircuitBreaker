import { HttpErrorResponse } from '@angular/common/http';

import { ApiError } from './models';

/** Maps a status string onto a semantic tone used by the `.badge--*` CSS classes. */
export function statusTone(status: string | null | undefined): string {
  switch (status) {
    case 'ACTIVE':
    case 'SUCCESS':
    case 'COMPLETED':
      return 'ok';
    case 'DEBITED':
    case 'PENDING':
    case 'PROCESSING':
      return 'info';
    case 'INITIATED':
      return 'neutral';
    case 'COMPENSATING':
    case 'FROZEN':
    case 'COMPENSATED':
      return 'warn';
    case 'FAILED':
    case 'BLOCKED':
      return 'bad';
    case 'CLOSED':
      return 'neutral';
    default:
      return 'neutral';
  }
}

/** Human friendly message for an HTTP failure, preferring the shared ApiError payload. */
export function apiErrorMessage(error: unknown): string {
  const response = error as HttpErrorResponse;
  const apiError = response?.error as ApiError | undefined;
  if (apiError && typeof apiError === 'object' && 'message' in apiError) {
    const fieldErrors = (apiError.fieldErrors ?? [])
      .map((detail) => detail.message)
      .filter((message): message is string => !!message);
    if (fieldErrors.length > 0) {
      return `${apiError.message} — ${fieldErrors.join('; ')}`;
    }
    return apiError.message;
  }
  if (response?.status === 0) {
    return 'Cannot reach the API gateway. Is the backend running on port 8080?';
  }
  return response?.message || 'Unexpected error, please try again.';
}

/** Groups a monetary value for display with two decimals. */
export function formatAmount(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return '0.00';
  }
  return new Intl.NumberFormat('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(value);
}

export function initials(fullName: string | null | undefined): string {
  if (!fullName) {
    return '??';
  }
  return fullName
    .split(/\s+/)
    .filter((part) => part.length > 0)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join('');
}
