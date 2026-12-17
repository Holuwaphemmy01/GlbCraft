import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { vi } from 'vitest';

import { RegisterComponent } from './register.component';

describe('RegisterComponent', () => {
  let httpMock: HttpTestingController;
  let router: Router;

  beforeEach(async () => {
    localStorage.clear();

    await TestBed.configureTestingModule({
      imports: [RegisterComponent],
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

  it('validates invalid email, short password, and mismatched confirmPassword', () => {
    const fixture = TestBed.createComponent(RegisterComponent);
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const emailInput = el.querySelector('#register-email') as HTMLInputElement;
    const passwordInput = el.querySelector('#register-password') as HTMLInputElement;
    const confirmInput = el.querySelector(
      '#register-confirm-password',
    ) as HTMLInputElement;
    const form = el.querySelector('form') as HTMLFormElement;

    emailInput.value = 'bad-email';
    emailInput.dispatchEvent(new Event('input'));
    passwordInput.value = '12345';
    passwordInput.dispatchEvent(new Event('input'));
    confirmInput.value = '67890';
    confirmInput.dispatchEvent(new Event('input'));
    form.dispatchEvent(new Event('submit'));
    fixture.detectChanges();

    expect(el.textContent).toContain('Enter a valid email address.');
    expect(el.textContent).toContain('Password must be at least 8 characters.');
    expect(el.textContent).toContain('Passwords do not match.');
    httpMock.expectNone('/api/auth/register');
  });

  it('renders conflict error banner with Sign In link on HTTP 409', () => {
    const fixture = TestBed.createComponent(RegisterComponent);
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const emailInput = el.querySelector('#register-email') as HTMLInputElement;
    const passwordInput = el.querySelector('#register-password') as HTMLInputElement;
    const confirmInput = el.querySelector(
      '#register-confirm-password',
    ) as HTMLInputElement;
    const form = el.querySelector('form') as HTMLFormElement;

    emailInput.value = 'existing@glbcraft.dev';
    emailInput.dispatchEvent(new Event('input'));
    passwordInput.value = 'StrongPass123!';
    passwordInput.dispatchEvent(new Event('input'));
    confirmInput.value = 'StrongPass123!';
    confirmInput.dispatchEvent(new Event('input'));
    form.dispatchEvent(new Event('submit'));

    const req = httpMock.expectOne('/api/auth/register');
    req.flush(
      { detail: 'A user with this email already exists.' },
      { status: 409, statusText: 'Conflict' },
    );
    fixture.detectChanges();

    const banner = el.querySelector('.error-banner');
    expect(banner?.textContent).toContain(
      'An account with this email already exists',
    );
    expect(banner?.querySelector('a')?.getAttribute('href')).toBe('/login');
  });

  it('navigates to /studio on successful registration', () => {
    const navigateSpy = vi.spyOn(router, 'navigate').mockResolvedValue(true);
    const fixture = TestBed.createComponent(RegisterComponent);
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const emailInput = el.querySelector('#register-email') as HTMLInputElement;
    const passwordInput = el.querySelector('#register-password') as HTMLInputElement;
    const confirmInput = el.querySelector(
      '#register-confirm-password',
    ) as HTMLInputElement;
    const form = el.querySelector('form') as HTMLFormElement;

    emailInput.value = 'new@glbcraft.dev';
    emailInput.dispatchEvent(new Event('input'));
    passwordInput.value = 'StrongPass123!';
    passwordInput.dispatchEvent(new Event('input'));
    confirmInput.value = 'StrongPass123!';
    confirmInput.dispatchEvent(new Event('input'));
    form.dispatchEvent(new Event('submit'));

    const req = httpMock.expectOne('/api/auth/register');
    expect(req.request.body).toEqual({
      email: 'new@glbcraft.dev',
      password: 'StrongPass123!',
    });
    req.flush(
      {
        access_token: 'jwt-token',
        token_type: 'bearer',
        user: {
          id: '2',
          email: 'new@glbcraft.dev',
          plan_tier: 'free',
          credits: 5,
          created_at: '2026-12-17T00:00:00Z',
        },
      },
      { status: 201, statusText: 'Created' },
    );
    fixture.detectChanges();

    expect(navigateSpy).toHaveBeenCalledWith(['/studio']);
  });
});
