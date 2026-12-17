import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';

import { HealthService } from './core/services/health.service';

type ApiConnectionState = 'checking' | 'online' | 'offline';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App implements OnInit {
  private readonly healthService = inject(HealthService);

  protected readonly apiState = signal<ApiConnectionState>('checking');
  protected readonly serviceName = signal<string>('GLBcraft API');
  protected readonly environment = signal<string>('');

  ngOnInit(): void {
    this.checkApiHealth();
  }

  protected checkApiHealth(): void {
    this.apiState.set('checking');

    this.healthService.checkHealth().subscribe({
      next: (res) => {
        if (res?.status === 'ok') {
          this.serviceName.set(res.service || 'GLBcraft API');
          this.environment.set(res.environment || '');
          this.apiState.set('online');
        } else {
          this.apiState.set('offline');
        }
      },
      error: () => {
        this.apiState.set('offline');
      },
    });
  }
}
