import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, catchError, finalize, of, tap, throwError } from 'rxjs';

import {
  AuthResponse,
  LoginRequest,
  RegisterRequest,
  User,
} from '../models/auth.models';

export const AUTH_TOKEN_STORAGE_KEY = 'glbcraft_access_token';

@Injectable({
  providedIn: 'root',
})
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);

  private readonly _token = signal<string | null>(this.readStoredToken());
  private readonly _currentUser = signal<User | null>(null);
  private readonly _isLoading = signal<boolean>(false);

  readonly currentUser = this._currentUser.asReadonly();
  readonly isLoading = this._isLoading.asReadonly();
  readonly isAuthenticated = computed(
    () => Boolean(this._token()) || this._currentUser() !== null,
  );

  getToken(): string | null {
    const token = this._token();
    if (token) {
      return token;
    }
    const stored = this.readStoredToken();
    if (stored) {
      this._token.set(stored);
    }
    return stored;
  }

  register(payload: RegisterRequest): Observable<AuthResponse> {
    this._isLoading.set(true);
    return this.http.post<AuthResponse>('/api/auth/register', payload).pipe(
      tap((response) => this.persistSession(response.access_token, response.user)),
      finalize(() => this._isLoading.set(false)),
    );
  }

  login(payload: LoginRequest): Observable<AuthResponse> {
    this._isLoading.set(true);
    return this.http.post<AuthResponse>('/api/auth/login', payload).pipe(
      tap((response) => this.persistSession(response.access_token, response.user)),
      finalize(() => this._isLoading.set(false)),
    );
  }

  fetchCurrentUser(): Observable<User> {
    this._isLoading.set(true);
    return this.http.get<User>('/api/auth/me').pipe(
      tap((user) => this._currentUser.set(user)),
      catchError((error) => {
        this.clearSession();
        return throwError(() => error);
      }),
      finalize(() => this._isLoading.set(false)),
    );
  }

  hydrateSession(): Observable<User | null> {
    const token = this.getToken();
    if (!token) {
      return of(null);
    }

    return this.fetchCurrentUser().pipe(
      catchError(() => {
        this.clearSession();
        return of(null);
      }),
    );
  }

  clearSession(): void {
    try {
      localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
    } catch {
      // Ignore storage errors in restricted environments
    }
    this._token.set(null);
    this._currentUser.set(null);
  }

  logout(): void {
    this.clearSession();
    void this.router.navigate(['/login'], { replaceUrl: true });
  }

  private persistSession(token: string, user: User): void {
    try {
      localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token);
    } catch {
      // Ignore storage errors in restricted environments
    }
    this._token.set(token);
    this._currentUser.set(user);
  }

  private readStoredToken(): string | null {
    try {
      return localStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
    } catch {
      return null;
    }
  }
}
