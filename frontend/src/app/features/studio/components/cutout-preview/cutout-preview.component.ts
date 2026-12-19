import { Component, computed, effect, input, output, signal } from '@angular/core';

import { ProcessedImageResult } from '../../../../core/models/image-prep.models';

export type CheckerboardTheme = 'dark' | 'light';

@Component({
  selector: 'app-cutout-preview',
  templateUrl: './cutout-preview.component.html',
  styleUrl: './cutout-preview.component.scss',
})
export class CutoutPreviewComponent {
  readonly processedImage = input<ProcessedImageResult | null>(null);
  readonly clearRequested = output<void>();

  protected readonly checkerTheme = signal<CheckerboardTheme>('dark');
  protected readonly originalLoadError = signal(false);
  protected readonly cutoutLoadError = signal(false);
  protected readonly cacheVersion = signal(1);

  protected readonly originalSrc = computed(() => {
    const img = this.processedImage();
    if (!img) {
      return '';
    }
    return this.appendCacheBust(img.original_url, this.cacheVersion());
  });

  protected readonly cutoutSrc = computed(() => {
    const img = this.processedImage();
    if (!img) {
      return '';
    }
    return this.appendCacheBust(img.cutout_url, this.cacheVersion());
  });

  constructor() {
    effect(() => {
      // Reset load error flags and refresh cache-bust version whenever a new result arrives
      this.processedImage();
      this.originalLoadError.set(false);
      this.cutoutLoadError.set(false);
      this.cacheVersion.update((v) => v + 1);
    });
  }

  protected toggleCheckerTheme(): void {
    this.checkerTheme.update((mode) => (mode === 'dark' ? 'light' : 'dark'));
  }

  protected onClear(): void {
    this.clearRequested.emit();
  }

  protected onImageError(target: 'original' | 'cutout'): void {
    if (target === 'original') {
      this.originalLoadError.set(true);
    } else {
      this.cutoutLoadError.set(true);
    }
  }

  protected retryImage(target: 'original' | 'cutout'): void {
    if (target === 'original') {
      this.originalLoadError.set(false);
    } else {
      this.cutoutLoadError.set(false);
    }
    this.cacheVersion.update((v) => v + 1);
  }

  private appendCacheBust(url: string, version: number): string {
    const separator = url.includes('?') ? '&' : '?';
    return `${url}${separator}v=${version}`;
  }
}
