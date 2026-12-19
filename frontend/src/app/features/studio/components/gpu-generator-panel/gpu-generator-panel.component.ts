import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, input, output, signal } from '@angular/core';

import { ProcessedImageResult } from '../../../../core/models/image-prep.models';
import {
  GeneratedMeshResult,
  GenerateMeshRequest,
  GpuMode,
  GpuModelName,
} from '../../../../core/models/mesh-generation.models';
import { MeshGenerationService } from '../../../../core/services/mesh-generation.service';

export const COLAB_URL_STORAGE_KEY = 'glbcraft_colab_url';

export interface ResolutionOption {
  value: number;
  label: string;
  tag: string;
}

const HTTP_URL_REGEX = /^https?:\/\/[^\s/$.?#].[^\s]*$/i;

@Component({
  selector: 'app-gpu-generator-panel',
  templateUrl: './gpu-generator-panel.component.html',
  styleUrl: './gpu-generator-panel.component.scss',
})
export class GpuGeneratorPanelComponent {
  private readonly meshGenerationService = inject(MeshGenerationService);

  readonly processedImage = input<ProcessedImageResult | null>(null);
  readonly meshGenerated = output<GeneratedMeshResult>();

  protected readonly resolutionOptions: ResolutionOption[] = [
    { value: 192, label: '192', tag: 'Fast' },
    { value: 256, label: '256', tag: 'Standard' },
    { value: 320, label: '320', tag: 'High' },
    { value: 384, label: '384', tag: 'Ultra' },
  ];

  protected readonly mode = signal<GpuMode>('colab');
  protected readonly colabUrl = signal<string>(this.readSavedColabUrl());
  protected readonly mcResolution = signal<number>(256);
  protected readonly modelName = signal<GpuModelName>('triposr');
  protected readonly hfToken = signal<string>('');
  protected readonly isGenerating = signal<boolean>(false);
  protected readonly errorMessage = signal<string | null>(null);

  protected readonly isColabUrlValid = computed(() =>
    HTTP_URL_REGEX.test(this.colabUrl().trim()),
  );

  protected readonly canGenerate = computed(() => {
    if (!this.processedImage() || this.isGenerating()) {
      return false;
    }
    if (this.mode() === 'colab') {
      return this.isColabUrlValid();
    }
    return true;
  });

  protected selectMode(nextMode: GpuMode): void {
    if (this.isGenerating()) {
      return;
    }
    this.mode.set(nextMode);
    this.errorMessage.set(null);
  }

  protected onColabUrlInput(event: Event): void {
    const value = (event.target as HTMLInputElement).value;
    this.colabUrl.set(value);
    this.saveColabUrl(value);
  }

  protected selectResolution(resolution: number): void {
    if (!this.isGenerating()) {
      this.mcResolution.set(resolution);
    }
  }

  protected selectModel(model: GpuModelName): void {
    if (!this.isGenerating()) {
      this.modelName.set(model);
    }
  }

  protected onHfTokenInput(event: Event): void {
    this.hfToken.set((event.target as HTMLInputElement).value);
  }

  protected dismissError(): void {
    this.errorMessage.set(null);
  }

  protected onGenerate(): void {
    const image = this.processedImage();
    if (!image || !this.canGenerate()) {
      return;
    }

    this.errorMessage.set(null);
    this.isGenerating.set(true);

    const activeMode = this.mode();
    const payload: GenerateMeshRequest = {
      job_id: image.job_id,
      mode: activeMode,
      model_name: activeMode === 'colab' ? 'triposr' : this.modelName(),
      mc_resolution: this.mcResolution(),
      foreground_ratio: 0.85,
    };

    if (activeMode === 'colab') {
      payload.custom_url = this.colabUrl().trim();
    } else if (this.hfToken().trim()) {
      payload.hf_token = this.hfToken().trim();
    }

    this.meshGenerationService.generateMesh(payload).subscribe({
      next: (result) => {
        this.isGenerating.set(false);
        this.meshGenerated.emit(result);
      },
      error: (err: unknown) => {
        this.isGenerating.set(false);
        this.errorMessage.set(this.mapError(err));
      },
    });
  }

  private mapError(err: unknown): string {
    if (err instanceof HttpErrorResponse) {
      if (err.status === 0) {
        return 'Unable to reach GLBcraft API. Check that FastAPI is running.';
      }
      if (typeof err.error?.detail === 'string' && err.error.detail.trim()) {
        return err.error.detail;
      }
    }
    return '3D mesh generation failed. Please try again.';
  }

  private readSavedColabUrl(): string {
    try {
      return localStorage.getItem(COLAB_URL_STORAGE_KEY) ?? '';
    } catch {
      return '';
    }
  }

  private saveColabUrl(value: string): void {
    try {
      const trimmed = value.trim();
      if (trimmed) {
        localStorage.setItem(COLAB_URL_STORAGE_KEY, trimmed);
      } else {
        localStorage.removeItem(COLAB_URL_STORAGE_KEY);
      }
    } catch {
      // Ignore storage errors
    }
  }
}
