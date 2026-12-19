import { Component, signal, viewChild } from '@angular/core';

import { ProcessedImageResult } from '../../core/models/image-prep.models';
import { GeneratedMeshResult } from '../../core/models/mesh-generation.models';
import { CutoutPreviewComponent } from './components/cutout-preview/cutout-preview.component';
import { GpuGeneratorPanelComponent } from './components/gpu-generator-panel/gpu-generator-panel.component';
import { PhotoUploaderComponent } from './components/photo-uploader/photo-uploader.component';

@Component({
  selector: 'app-studio',
  imports: [PhotoUploaderComponent, GpuGeneratorPanelComponent, CutoutPreviewComponent],
  templateUrl: './studio.component.html',
  styleUrl: './studio.component.scss',
})
export class StudioComponent {
  private readonly uploader = viewChild(PhotoUploaderComponent);

  protected readonly processedImage = signal<ProcessedImageResult | null>(null);
  protected readonly generatedMesh = signal<GeneratedMeshResult | null>(null);

  protected onImageProcessed(result: ProcessedImageResult): void {
    this.processedImage.set(result);
    this.generatedMesh.set(null);
  }

  protected onMeshGenerated(result: GeneratedMeshResult): void {
    this.generatedMesh.set(result);
  }

  protected onClearImage(): void {
    this.processedImage.set(null);
    this.generatedMesh.set(null);
    this.uploader()?.reset();
  }

  protected formatSizeMb(bytes: number): string {
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }
}
