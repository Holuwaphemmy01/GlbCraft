import { Component, signal, viewChild } from '@angular/core';

import { ProcessedImageResult } from '../../core/models/image-prep.models';
import { CutoutPreviewComponent } from './components/cutout-preview/cutout-preview.component';
import { PhotoUploaderComponent } from './components/photo-uploader/photo-uploader.component';

@Component({
  selector: 'app-studio',
  imports: [PhotoUploaderComponent, CutoutPreviewComponent],
  templateUrl: './studio.component.html',
  styleUrl: './studio.component.scss',
})
export class StudioComponent {
  private readonly uploader = viewChild(PhotoUploaderComponent);

  protected readonly processedImage = signal<ProcessedImageResult | null>(null);

  protected onImageProcessed(result: ProcessedImageResult): void {
    this.processedImage.set(result);
  }

  protected onClearImage(): void {
    this.processedImage.set(null);
    this.uploader()?.reset();
  }
}
