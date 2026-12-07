import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { AuthService } from './auth.service';
import { LoginResponse } from './models';

describe('AuthService', () => {
  let service: AuthService;
  let httpMock: HttpTestingController;

  const loginResponse: LoginResponse = {
    accessToken: 'jwt-token-value',
    tokenType: 'Bearer',
    expiresInSeconds: 3600,
    username: 'teller1',
    fullName: 'Priya Sharma',
    roles: ['TELLER'],
    customerId: null
  };

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])]
    });
    service = TestBed.inject(AuthService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
    localStorage.clear();
  });

  it('should be unauthenticated before login', () => {
    expect(service.isAuthenticated()).toBeFalse();
    expect(service.roles()).toEqual([]);
  });

  it('stores the token, profile and roles after a successful login', () => {
    service.login({ username: 'teller1', password: 'Teller@123' }).subscribe();

    const request = httpMock.expectOne('/api/auth/login');
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({ username: 'teller1', password: 'Teller@123' });
    request.flush(loginResponse);

    expect(service.isAuthenticated()).toBeTrue();
    expect(service.token()).toBe('jwt-token-value');
    expect(service.displayName()).toBe('Priya Sharma');
    expect(service.roles()).toEqual(['TELLER']);
    expect(service.hasRole('TELLER')).toBeTrue();
    expect(service.hasRole('ADMIN')).toBeFalse();
    expect(localStorage.getItem('bfo.access-token')).toBe('jwt-token-value');
  });

  it('clears the session on logout', () => {
    service.login({ username: 'teller1', password: 'Teller@123' }).subscribe();
    httpMock.expectOne('/api/auth/login').flush(loginResponse);

    service.logout(false);

    expect(service.isAuthenticated()).toBeFalse();
    expect(service.token()).toBeNull();
    expect(localStorage.getItem('bfo.access-token')).toBeNull();
  });
});
