import { HttpErrorResponse } from '@angular/common/http';
import { Component, ElementRef, inject, output, signal, viewChild } from '@angular/core';

import { ProcessedImageResult } from '../../../../core/models/image-prep.models';
import { ImagePrepService } from '../../../../core/services/image-prep.service';

const ALLOWED_EXTENSIONS = new Set(['.jpg', '.jpeg', '.png', '.webp']);
const MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024; // 15 MB

@Component({
  selector: 'app-photo-uploader',
  templateUrl: './photo-uploader.component.html',
  styleUrl: './photo-uploader.component.scss',
})
export class PhotoUploaderComponent {
  private readonly imagePrepService = inject(ImagePrepService);
  private readonly fileInput = viewChild<ElementRef<HTMLInputElement>>('fileInput');

  readonly imageProcessed = output<ProcessedImageResult>();

  protected readonly isDragOver = signal(false);
  protected readonly isProcessing = signal(false);
  protected readonly removeBg = signal(true);
  protected readonly selectedFile = signal<File | null>(null);
  protected readonly errorMessage = signal<string | null>(null);

  reset(): void {
    this.selectedFile.set(null);
    this.errorMessage.set(null);
    this.isDragOver.set(false);
    this.isProcessing.set(false);
    const inputEl = this.fileInput()?.nativeElement;
    if (inputEl) {
      inputEl.value = '';
    }
  }

  protected openFileDialog(): void {
    if (this.isProcessing()) {
      return;
    }
    this.fileInput()?.nativeElement.click();
  }

  protected onDragOver(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    if (!this.isProcessing()) {
      this.isDragOver.set(true);
    }
  }

  protected onDragLeave(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragOver.set(false);
  }

  protected onDrop(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragOver.set(false);
    if (this.isProcessing()) {
      return;
    }

    const file = event.dataTransfer?.files?.[0];
    if (file) {
      this.handleFileSelection(file);
    }
  }

  protected onFileInputChange(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (file) {
      this.handleFileSelection(file);
    }
    input.value = '';
  }

  protected onToggleRemoveBg(event: Event): void {
    const checked = (event.target as HTMLInputElement).checked;
    this.removeBg.set(checked);

    const file = this.selectedFile();
    if (file && !this.isProcessing()) {
      this.uploadAndProcess(file, checked);
    }
  }

  protected dismissError(): void {
    this.errorMessage.set(null);
  }

  protected formatBytes(bytes: number): string {
    if (bytes < 1024) {
      return `${bytes} B`;
    }
    if (bytes < 1024 * 1024) {
      return `${(bytes / 1024).toFixed(1)} KB`;
    }
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  private handleFileSelection(file: File): void {
    this.errorMessage.set(null);

    const extIndex = file.name.lastIndexOf('.');
    const ext = extIndex >= 0 ? file.name.slice(extIndex).toLowerCase() : '';
    if (!ALLOWED_EXTENSIONS.has(ext)) {
      this.errorMessage.set(
        'Unsupported file format. Please choose a JPG, PNG, or WEBP image.',
      );
      return;
    }

    if (file.size === 0) {
      this.errorMessage.set('Selected image file is empty.');
      return;
    }

    if (file.size > MAX_FILE_SIZE_BYTES) {
      this.errorMessage.set('Image exceeds the 15 MB limit. Please choose a smaller photo.');
      return;
    }

    this.selectedFile.set(file);
    this.uploadAndProcess(file, this.removeBg());
  }

  private uploadAndProcess(file: File, removeBg: boolean): void {
    this.isProcessing.set(true);
    this.errorMessage.set(null);

    this.imagePrepService.removeBackground(file, removeBg).subscribe({
      next: (result) => {
        this.isProcessing.set(false);
        this.imageProcessed.emit(result);
      },
      error: (err: unknown) => {
        this.isProcessing.set(false);
        this.errorMessage.set(this.mapError(err));
      },
    });
  }

  private mapError(err: unknown): string {
    if (err instanceof HttpErrorResponse) {
      if (err.status === 0 || err.status >= 502) {
        return 'Unable to reach GLBcraft API. Check that FastAPI is running.';
      }
      if (err.status === 413) {
        return 'Image exceeds the 15 MB server upload limit.';
      }
      if (typeof err.error?.detail === 'string' && err.error.detail.trim()) {
        return err.error.detail;
      }
    }
    return 'Background processing failed. Please try another photo.';
  }
}
