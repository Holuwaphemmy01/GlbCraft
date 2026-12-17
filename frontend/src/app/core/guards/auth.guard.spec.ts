import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import {
  ActivatedRouteSnapshot,
  provideRouter,
  Router,
  RouterStateSnapshot,
  UrlTree,
} from '@angular/router';

import { AUTH_TOKEN_STORAGE_KEY } from '../services/auth.service';
import { authGuard, guestGuard } from './auth.guard';

describe('Route Guards (authGuard & guestGuard)', () => {
  let router: Router;
  const dummyRoute = {} as ActivatedRouteSnapshot;
  const dummyState = {} as RouterStateSnapshot;

  beforeEach(() => {
    localStorage.clear();

    TestBed.configureTestingModule({
      providers: [provideRouter([]), provideHttpClient()],
    });

    router = TestBed.inject(Router);
  });

  afterEach(() => {
    localStorage.clear();
  });

  it('authGuard redirects unauthenticated users to /login', () => {
    const result = TestBed.runInInjectionContext(() => authGuard(dummyRoute, dummyState));

    expect(result instanceof UrlTree).toBe(true);
    expect(router.serializeUrl(result as UrlTree)).toBe('/login');
  });

  it('authGuard allows authenticated users to access /studio', () => {
    localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, 'valid-jwt-token');

    const result = TestBed.runInInjectionContext(() => authGuard(dummyRoute, dummyState));

    expect(result).toBe(true);
  });

  it('guestGuard allows unauthenticated users to access /login', () => {
    const result = TestBed.runInInjectionContext(() => guestGuard(dummyRoute, dummyState));

    expect(result).toBe(true);
  });

  it('guestGuard redirects authenticated users to /studio', () => {
    localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, 'valid-jwt-token');

    const result = TestBed.runInInjectionContext(() => guestGuard(dummyRoute, dummyState));

    expect(result instanceof UrlTree).toBe(true);
    expect(router.serializeUrl(result as UrlTree)).toBe('/studio');
  });
});
