import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { vi } from 'vitest';

import { AUTH_TOKEN_STORAGE_KEY, AuthService } from '../../../core/services/auth.service';
import { TopNavbarComponent } from './top-navbar.component';

describe('TopNavbarComponent', () => {
  let httpMock: HttpTestingController;
  let authService: AuthService;
  let router: Router;

  beforeEach(async () => {
    localStorage.clear();

    await TestBed.configureTestingModule({
      imports: [TopNavbarComponent],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    }).compileComponents();

    httpMock = TestBed.inject(HttpTestingController);
    authService = TestBed.inject(AuthService);
    router = TestBed.inject(Router);
  });

  afterEach(() => {
    httpMock.verify();
    localStorage.clear();
  });

  it('displays logged-in user email, plan tier badge, and credits count', () => {
    localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, 'valid-jwt-token');
    authService.fetchCurrentUser().subscribe();

    const meReq = httpMock.expectOne('/api/auth/me');
    meReq.flush({
      id: 'user-1',
      email: 'creator@glbcraft.dev',
      plan_tier: 'pro',
      credits: 12,
      created_at: '2026-12-17T00:00:00Z',
    });

    const fixture = TestBed.createComponent(TopNavbarComponent);
    fixture.detectChanges();

    const healthReq = httpMock.expectOne('/api/health');
    healthReq.flush({
      status: 'ok',
      service: 'GLBcraft API',
      environment: 'development',
    });
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('.user-email')?.textContent?.trim()).toBe(
      'creator@glbcraft.dev',
    );
    expect(el.querySelector('.plan-pill')?.textContent?.trim()).toBe('pro');
    expect(el.querySelector('.credits-count')?.textContent?.trim()).toBe('12 credits');
    expect(el.querySelector('.api-dot')?.classList.contains('online')).toBe(true);
  });

  it('logs out, clears localStorage, and navigates to /login with replaceUrl when Logout is clicked', () => {
    localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, 'valid-jwt-token');
    const logoutSpy = vi.spyOn(authService, 'logout');
    const navigateSpy = vi.spyOn(router, 'navigate').mockResolvedValue(true);

    const fixture = TestBed.createComponent(TopNavbarComponent);
    fixture.detectChanges();

    const healthReq = httpMock.expectOne('/api/health');
    healthReq.flush({
      status: 'ok',
      service: 'GLBcraft API',
      environment: 'development',
    });
    fixture.detectChanges();

    const logoutBtn = fixture.nativeElement.querySelector(
      '.logout-btn',
    ) as HTMLButtonElement;
    logoutBtn.click();

    expect(logoutSpy).toHaveBeenCalledOnce();
    expect(localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)).toBeNull();
    expect(authService.currentUser()).toBeNull();
    expect(navigateSpy).toHaveBeenCalledWith(['/login'], { replaceUrl: true });
  });
});
