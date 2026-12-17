import { Component } from '@angular/core';

@Component({
  selector: 'app-studio-placeholder',
  template: `
    <section class="workspace-placeholder">
      <div class="placeholder-glow" aria-hidden="true"></div>
      <span class="placeholder-pill">Protected Route</span>
      <h2>GLBcraft Studio (Protected Route)</h2>
      <p>Image-to-3D generation workspace will mount here in Task 4.</p>
    </section>
  `,
})
export class StudioPlaceholderComponent {}
