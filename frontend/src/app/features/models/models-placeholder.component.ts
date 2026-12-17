import { Component } from '@angular/core';

@Component({
  selector: 'app-models-placeholder',
  template: `
    <section class="workspace-placeholder">
      <div class="placeholder-glow" aria-hidden="true"></div>
      <span class="placeholder-pill">Protected Route</span>
      <h2>My Models (Protected Route)</h2>
      <p>Generated GLB assets and history will appear here.</p>
    </section>
  `,
})
export class ModelsPlaceholderComponent {}
