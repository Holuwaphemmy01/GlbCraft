import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import {
  AbstractControl,
  FormBuilder,
  ReactiveFormsModule,
  ValidationErrors,
  ValidatorFn,
  Validators,
} from '@angular/forms';
import { Router, RouterLink, RouterLinkActive } from '@angular/router';

import { AuthService } from '../../../core/services/auth.service';

export const passwordsMatchValidator: ValidatorFn = (
  group: AbstractControl,
): ValidationErrors | null => {
  const password = group.get('password')?.value;
  const confirmPassword = group.get('confirmPassword')?.value;
  if (!confirmPassword) {
    return null;
  }
  return password === confirmPassword ? null : { passwordsMismatch: true };
};

@Component({
  selector: 'app-register',
  imports: [ReactiveFormsModule, RouterLink, RouterLinkActive],
  templateUrl: './register.component.html',
  styleUrl: '../auth-shared.scss',
})
export class RegisterComponent {
  private readonly fb = inject(FormBuilder);
  private readonly authService = inject(AuthService);
  private readonly router = inject(Router);

  protected readonly isSubmitting = signal(false);
  protected readonly errorMessage = signal<string | null>(null);
  protected readonly showSignInLink = signal(false);
  protected readonly showPassword = signal(false);
  protected readonly showConfirmPassword = signal(false);
  protected readonly submitted = signal(false);

  protected readonly form = this.fb.nonNullable.group(
    {
      email: ['', [Validators.required, Validators.email]],
      password: [
        '',
        [Validators.required, Validators.minLength(8), Validators.maxLength(128)],
      ],
      confirmPassword: ['', [Validators.required]],
    },
    { validators: passwordsMatchValidator },
  );

  protected togglePasswordVisibility(): void {
    this.showPassword.update((visible) => !visible);
  }

  protected toggleConfirmPasswordVisibility(): void {
    this.showConfirmPassword.update((visible) => !visible);
  }

  protected dismissError(): void {
    this.errorMessage.set(null);
    this.showSignInLink.set(false);
  }

  protected showFieldError(
    controlName: 'email' | 'password' | 'confirmPassword',
  ): boolean {
    const control = this.form.controls[controlName];
    const hasMismatch =
      controlName === 'confirmPassword' && this.form.hasError('passwordsMismatch');
    return (
      (control.invalid || hasMismatch) &&
      (control.touched || control.dirty || this.submitted())
    );
  }

  protected onSubmit(): void {
    this.submitted.set(true);
    this.errorMessage.set(null);
    this.showSignInLink.set(false);

    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.isSubmitting.set(true);
    const { email, password } = this.form.getRawValue();

    this.authService.register({ email: email.trim(), password }).subscribe({
      next: () => {
        this.isSubmitting.set(false);
        void this.router.navigate(['/studio']);
      },
      error: (err: unknown) => {
        this.isSubmitting.set(false);
        this.handleError(err);
      },
    });
  }

  private handleError(err: unknown): void {
    if (err instanceof HttpErrorResponse) {
      if (err.status === 409) {
        this.errorMessage.set('An account with this email already exists');
        this.showSignInLink.set(true);
        return;
      }
      if (err.status === 0 || err.status >= 502) {
        this.errorMessage.set('Unable to reach GLBcraft API');
        return;
      }
      if (typeof err.error?.detail === 'string' && err.error.detail.trim()) {
        this.errorMessage.set(err.error.detail);
        return;
      }
    }
    this.errorMessage.set('Registration failed. Please try again.');
  }
}
