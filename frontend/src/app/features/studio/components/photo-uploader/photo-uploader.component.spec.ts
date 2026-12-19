import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { ProcessedImageResult } from '../../../../core/models/image-prep.models';
import { PhotoUploaderComponent } from './photo-uploader.component';

describe('PhotoUploaderComponent', () => {
  let httpMock: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PhotoUploaderComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('rejects unsupported file extensions client-side without calling API', () => {
    const fixture = TestBed.createComponent(PhotoUploaderComponent);
    fixture.detectChanges();

    const input = fixture.nativeElement.querySelector(
      'input[type="file"]',
    ) as HTMLInputElement;
    const badFile = new File(['hello'], 'notes.txt', { type: 'text/plain' });

    Object.defineProperty(input, 'files', { value: [badFile], configurable: true });
    input.dispatchEvent(new Event('change'));
    fixture.detectChanges();

    const errorEl = fixture.nativeElement.querySelector('.upload-error');
    expect(errorEl?.textContent).toContain('Unsupported file format');
    httpMock.expectNone('/api/remove-bg');
  });

  it('uploads valid image and re-runs /api/remove-bg when toggle is flipped', () => {
    const fixture = TestBed.createComponent(PhotoUploaderComponent);
    const emitted: ProcessedImageResult[] = [];
    fixture.componentInstance.imageProcessed.subscribe((res) => emitted.push(res));
    fixture.detectChanges();

    const input = fixture.nativeElement.querySelector(
      'input[type="file"]',
    ) as HTMLInputElement;
    const photo = new File([new Uint8Array([1, 2, 3])], 'sneaker.jpg', {
      type: 'image/jpeg',
    });

    Object.defineProperty(input, 'files', { value: [photo], configurable: true });
    input.dispatchEvent(new Event('change'));
    fixture.detectChanges();

    const firstReq = httpMock.expectOne('/api/remove-bg');
    expect(firstReq.request.method).toBe('POST');
    expect((firstReq.request.body as FormData).get('remove_bg')).toBe('true');

    const mockResult: ProcessedImageResult = {
      job_id: 'job-1',
      original_filename: 'sneaker.jpg',
      original_url: '/api/files/uploads/job-1_original.png',
      cutout_url: '/api/files/cutouts/job-1_cutout.png',
      width: 1024,
      height: 768,
      bg_removed: true,
    };
    firstReq.flush(mockResult);
    fixture.detectChanges();

    expect(emitted.length).toBe(1);
    expect(emitted[0].job_id).toBe('job-1');

    // Flip "Remove Background (CPU)" toggle to false -> auto re-runs /api/remove-bg
    const toggle = fixture.nativeElement.querySelector(
      'input[type="checkbox"]',
    ) as HTMLInputElement;
    toggle.checked = false;
    toggle.dispatchEvent(new Event('change'));
    fixture.detectChanges();

    const secondReq = httpMock.expectOne('/api/remove-bg');
    expect((secondReq.request.body as FormData).get('remove_bg')).toBe('false');
    secondReq.flush({ ...mockResult, job_id: 'job-2', bg_removed: false });
    fixture.detectChanges();

    expect(emitted.length).toBe(2);
    expect(emitted[1].bg_removed).toBe(false);
  });
});
