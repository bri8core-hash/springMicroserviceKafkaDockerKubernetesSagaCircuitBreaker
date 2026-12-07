import { HttpErrorResponse } from '@angular/common/http';

import { apiErrorMessage, formatAmount, initials, statusTone } from './format';

describe('format helpers', () => {
  it('maps statuses onto semantic tones', () => {
    expect(statusTone('COMPLETED')).toBe('ok');
    expect(statusTone('DEBITED')).toBe('info');
    expect(statusTone('COMPENSATING')).toBe('warn');
    expect(statusTone('FAILED')).toBe('bad');
    expect(statusTone('INITIATED')).toBe('neutral');
    expect(statusTone(undefined)).toBe('neutral');
  });

  it('prefers the shared ApiError payload and flattens field errors', () => {
    const error = new HttpErrorResponse({
      status: 400,
      error: {
        timestamp: '2026-01-01T00:00:00Z',
        status: 400,
        error: 'Bad Request',
        code: 'VALIDATION_FAILED',
        message: 'Validation failed',
        path: '/api/transfers',
        fieldErrors: [{ field: 'amount', message: 'amount must be positive' }]
      }
    });

    expect(apiErrorMessage(error)).toContain('Validation failed');
    expect(apiErrorMessage(error)).toContain('amount must be positive');
  });

  it('explains connection failures', () => {
    const error = new HttpErrorResponse({ status: 0 });

    expect(apiErrorMessage(error)).toContain('API gateway');
  });

  it('formats amounts with two decimals', () => {
    expect(formatAmount(1250)).toBe('1,250.00');
    expect(formatAmount(null)).toBe('0.00');
  });

  it('derives initials', () => {
    expect(initials('Diya Nair')).toBe('DN');
    expect(initials('')).toBe('??');
  });
});
