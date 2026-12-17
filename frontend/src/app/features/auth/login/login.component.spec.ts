import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { vi } from 'vitest';

import { LoginComponent } from './login.component';

describe('LoginComponent', () => {
  let httpMock: HttpTestingController;
  let router: Router;

  beforeEach(async () => {
    localStorage.clear();

    await TestBed.configureTestingModule({
      imports: [LoginComponent],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    }).compileComponents();

    httpMock = TestBed.inject(HttpTestingController);
    router = TestBed.inject(Router);
  });

  afterEach(() => {
    httpMock.verify();
    localStorage.clear();
  });

  it('shows validation errors for invalid email and short password without calling API', () => {
    const fixture = TestBed.createComponent(LoginComponent);
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const emailInput = el.querySelector('#login-email') as HTMLInputElement;
    const passwordInput = el.querySelector('#login-password') as HTMLInputElement;
    const form = el.querySelector('form') as HTMLFormElement;

    emailInput.value = 'not-an-email';
    emailInput.dispatchEvent(new Event('input'));
    passwordInput.value = 'short';
    passwordInput.dispatchEvent(new Event('input'));
    form.dispatchEvent(new Event('submit'));
    fixture.detectChanges();

    expect(el.textContent).toContain('Enter a valid email address.');
    expect(el.textContent).toContain('Password must be at least 8 characters.');
    httpMock.expectNone('/api/auth/login');
  });

  it('renders dismissible error banner on HTTP 401 invalid credentials', () => {
    const fixture = TestBed.createComponent(LoginComponent);
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const emailInput = el.querySelector('#login-email') as HTMLInputElement;
    const passwordInput = el.querySelector('#login-password') as HTMLInputElement;
    const form = el.querySelector('form') as HTMLFormElement;

    emailInput.value = 'artist@glbcraft.dev';
    emailInput.dispatchEvent(new Event('input'));
    passwordInput.value = 'WrongPass123!';
    passwordInput.dispatchEvent(new Event('input'));
    form.dispatchEvent(new Event('submit'));
    fixture.detectChanges();

    const req = httpMock.expectOne('/api/auth/login');
    req.flush(
      { detail: 'Invalid email or password.' },
      { status: 401, statusText: 'Unauthorized' },
    );
    fixture.detectChanges();

    const banner = el.querySelector('.error-banner');
    expect(banner?.textContent).toContain('Invalid email or password');

    const dismissBtn = el.querySelector('.error-dismiss') as HTMLButtonElement;
    dismissBtn.click();
    fixture.detectChanges();

    expect(el.querySelector('.error-banner')).toBeNull();
  });

  it('navigates to /studio on successful login', () => {
    const navigateSpy = vi.spyOn(router, 'navigate').mockResolvedValue(true);
    const fixture = TestBed.createComponent(LoginComponent);
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const emailInput = el.querySelector('#login-email') as HTMLInputElement;
    const passwordInput = el.querySelector('#login-password') as HTMLInputElement;
    const form = el.querySelector('form') as HTMLFormElement;

    emailInput.value = 'artist@glbcraft.dev';
    emailInput.dispatchEvent(new Event('input'));
    passwordInput.value = 'StrongPass123!';
    passwordInput.dispatchEvent(new Event('input'));
    form.dispatchEvent(new Event('submit'));

    const req = httpMock.expectOne('/api/auth/login');
    req.flush({
      access_token: 'jwt-token',
      token_type: 'bearer',
      user: {
        id: '1',
        email: 'artist@glbcraft.dev',
        plan_tier: 'free',
        credits: 5,
        created_at: '2026-12-17T00:00:00Z',
      },
    });
    fixture.detectChanges();

    expect(navigateSpy).toHaveBeenCalledWith(['/studio']);
  });
});
