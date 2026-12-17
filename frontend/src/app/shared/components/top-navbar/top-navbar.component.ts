import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

import { AuthService } from '../../../core/services/auth.service';
import { HealthService } from '../../../core/services/health.service';

type ApiHealthState = 'checking' | 'online' | 'offline';

@Component({
  selector: 'app-top-navbar',
  imports: [RouterLink, RouterLinkActive],
  templateUrl: './top-navbar.component.html',
  styleUrl: './top-navbar.component.scss',
})
export class TopNavbarComponent implements OnInit {
  private readonly authService = inject(AuthService);
  private readonly healthService = inject(HealthService);

  protected readonly currentUser = this.authService.currentUser;
  protected readonly apiState = signal<ApiHealthState>('checking');
  protected readonly apiTooltip = signal<string>('Checking GLBcraft API…');

  ngOnInit(): void {
    this.healthService.checkHealth().subscribe({
      next: (res) => {
        if (res?.status === 'ok') {
          this.apiState.set('online');
          this.apiTooltip.set(`API Online — ${res.service || 'GLBcraft API'}`);
        } else {
          this.apiState.set('offline');
          this.apiTooltip.set('API Offline');
        }
      },
      error: () => {
        this.apiState.set('offline');
        this.apiTooltip.set('API Offline');
      },
    });
  }

  protected onLogout(): void {
    this.authService.logout();
  }
}
