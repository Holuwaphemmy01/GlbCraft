import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';

import { TopNavbarComponent } from '../../components/top-navbar/top-navbar.component';

@Component({
  selector: 'app-studio-layout',
  imports: [TopNavbarComponent, RouterOutlet],
  template: `
    <div class="studio-layout">
      <app-top-navbar />
      <main class="studio-main">
        <router-outlet />
      </main>
    </div>
  `,
  styles: `
    .studio-layout {
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      background-color: var(--bg-canvas);
      background-image:
        radial-gradient(circle at 15% 0%, rgba(99, 102, 241, 0.12), transparent 40%),
        radial-gradient(circle at 85% 0%, rgba(6, 182, 212, 0.08), transparent 35%);
    }
    .studio-main {
      flex: 1;
      display: flex;
      flex-direction: column;
    }
  `,
})
export class StudioLayoutComponent {}
