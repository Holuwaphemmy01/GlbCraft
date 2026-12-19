import { TestBed } from '@angular/core/testing';

import { ProcessedImageResult } from '../../../../core/models/image-prep.models';
import { CutoutPreviewComponent } from './cutout-preview.component';

describe('CutoutPreviewComponent', () => {
  const sampleResult: ProcessedImageResult = {
    job_id: 'abc123',
    original_filename: 'chair_3_4.jpg',
    original_url: '/api/files/uploads/abc123_original.png',
    cutout_url: '/api/files/cutouts/abc123_cutout.png',
    width: 1024,
    height: 768,
    bg_removed: true,
  };

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [CutoutPreviewComponent],
    }).compileComponents();
  });

  it('renders empty state and single-photo guidance tip when processedImage is null', () => {
    const fixture = TestBed.createComponent(CutoutPreviewComponent);
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('.empty-state')).not.toBeNull();
    expect(el.textContent).toContain('Upload a real-life photo to inspect your cutout');
    expect(el.textContent).toContain('Single-photo mode infers unseen sides automatically');
  });

  it('renders original and cutout images with dimensions and CPU badge when provided', () => {
    const fixture = TestBed.createComponent(CutoutPreviewComponent);
    fixture.componentRef.setInput('processedImage', sampleResult);
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const origImg = el.querySelector('.original-img') as HTMLImageElement;
    const cutoutImg = el.querySelector('.cutout-img') as HTMLImageElement;

    expect(origImg).not.toBeNull();
    expect(cutoutImg).not.toBeNull();
    expect(origImg.getAttribute('src')).toContain(sampleResult.original_url);
    expect(cutoutImg.getAttribute('src')).toContain(sampleResult.cutout_url);
    expect(el.querySelector('.meta-dimensions')?.textContent).toContain('1024 × 768 px');
    expect(el.querySelector('.status-pill')?.textContent).toContain(
      'Background Removed (CPU)',
    );
  });

  it('toggles checkerboard theme between dark and light and emits clearRequested', () => {
    const fixture = TestBed.createComponent(CutoutPreviewComponent);
    fixture.componentRef.setInput('processedImage', sampleResult);
    let cleared = false;
    fixture.componentInstance.clearRequested.subscribe(() => {
      cleared = true;
    });
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const canvas = el.querySelector('.cutout-canvas') as HTMLElement;
    const toggleBtn = el.querySelector('.checker-toggle') as HTMLButtonElement;

    expect(canvas.classList.contains('checker-dark')).toBe(true);
    expect(canvas.classList.contains('checker-light')).toBe(false);

    toggleBtn.click();
    fixture.detectChanges();

    expect(canvas.classList.contains('checker-light')).toBe(true);
    expect(canvas.classList.contains('checker-dark')).toBe(false);

    const clearBtn = el.querySelector('.clear-btn') as HTMLButtonElement;
    clearBtn.click();
    expect(cleared).toBe(true);
  });
});
