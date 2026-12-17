import { Component, inject } from '@angular/core';

import { AuthService } from '../../core/services/auth.service';

@Component({
  selector: 'app-studio-placeholder',
  template: `
    <section class="studio-card">
      <div class="studio-glow" aria-hidden="true"></div>
      <span class="studio-pill">Protected Route</span>
      <h2>GLBcraft Studio</h2>
      @if (user(); as current) {
        <p class="session-summary">
          Signed in as <strong>{{ current.email }}</strong>
        </p>
        <div class="session-meta">
          <span>Plan: <strong>{{ current.plan_tier }}</strong></span>
          <span>Credits: <strong>{{ current.credits }}</strong></span>
        </div>
      } @else {
        <p class="session-summary">Restoring studio session…</p>
      }
      <p class="studio-note">
        Image-to-3D generation workspace will mount here in Task 4.
      </p>
    </section>
  `,
  styles: `
    .studio-card {
      position: relative;
      width: 100%;
      max-width: 520px;
      margin: 48px auto;
      padding: 32px;
      border-radius: 12px;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      text-align: center;
      overflow: hidden;
    }
    .studio-glow {
      position: absolute;
      top: 0;
      left: 50%;
      transform: translateX(-50%);
      width: 65%;
      height: 2px;
      background: var(--accent-gradient);
    }
    .studio-pill {
      display: inline-block;
      padding: 4px 12px;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--accent-cyan);
      background: rgba(6, 182, 212, 0.1);
      border: 1px solid rgba(6, 182, 212, 0.28);
    }
    h2 {
      margin: 14px 0 10px;
      font-size: 1.35rem;
      color: var(--text-primary);
    }
    .session-summary {
      margin: 0 0 12px;
      color: var(--text-primary);
      font-size: 0.95rem;
    }
    .session-meta {
      display: inline-flex;
      gap: 16px;
      padding: 8px 16px;
      margin-bottom: 14px;
      border-radius: 999px;
      background: rgba(11, 15, 25, 0.7);
      border: 1px solid var(--border-subtle);
      color: var(--text-muted);
      font-size: 0.85rem;
    }
    .session-meta strong {
      color: var(--accent-cyan);
      text-transform: uppercase;
    }
    .studio-note {
      margin: 0;
      color: var(--text-muted);
      font-size: 0.875rem;
    }
  `,
})
export class StudioPlaceholderComponent {
  private readonly authService = inject(AuthService);
  protected readonly user = this.authService.currentUser;
}
