import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { ProcessedImageResult } from '../../../../core/models/image-prep.models';
import { GeneratedMeshResult } from '../../../../core/models/mesh-generation.models';
import {
  COLAB_URL_STORAGE_KEY,
  GpuGeneratorPanelComponent,
} from './gpu-generator-panel.component';

describe('GpuGeneratorPanelComponent', () => {
  let httpMock: HttpTestingController;

  const sampleImage: ProcessedImageResult = {
    job_id: 'job-abc',
    original_filename: 'lamp.jpg',
    original_url: '/api/files/uploads/job-abc_original.png',
    cutout_url: '/api/files/cutouts/job-abc_cutout.png',
    width: 1024,
    height: 768,
    bg_removed: true,
  };

  beforeEach(async () => {
    localStorage.clear();

    await TestBed.configureTestingModule({
      imports: [GpuGeneratorPanelComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
    localStorage.clear();
  });

  it('defaults to Colab mode, disables Generate when no cutout is loaded, and persists URL in localStorage', () => {
    localStorage.setItem(COLAB_URL_STORAGE_KEY, 'https://saved.gradio.live');

    const fixture = TestBed.createComponent(GpuGeneratorPanelComponent);
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const urlInput = el.querySelector('#colab-url-input') as HTMLInputElement;
    const generateBtn = el.querySelector('.generate-btn') as HTMLButtonElement;

    expect(urlInput.value).toBe('https://saved.gradio.live');
    expect(generateBtn.disabled).toBe(true);

    urlInput.value = 'https://updated.gradio.live';
    urlInput.dispatchEvent(new Event('input'));
    fixture.detectChanges();

    expect(localStorage.getItem(COLAB_URL_STORAGE_KEY)).toBe(
      'https://updated.gradio.live',
    );
  });

  it('submits POST /api/generate in Colab mode and emits meshGenerated', () => {
    localStorage.setItem(COLAB_URL_STORAGE_KEY, 'https://worker.gradio.live');

    const fixture = TestBed.createComponent(GpuGeneratorPanelComponent);
    fixture.componentRef.setInput('processedImage', sampleImage);
    const emitted: GeneratedMeshResult[] = [];
    fixture.componentInstance.meshGenerated.subscribe((res) => emitted.push(res));
    fixture.detectChanges();

    const generateBtn = fixture.nativeElement.querySelector(
      '.generate-btn',
    ) as HTMLButtonElement;
    expect(generateBtn.disabled).toBe(false);

    generateBtn.click();
    fixture.detectChanges();

    const req = httpMock.expectOne('/api/generate');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({
      job_id: 'job-abc',
      mode: 'colab',
      model_name: 'triposr',
      custom_url: 'https://worker.gradio.live',
      mc_resolution: 256,
      foreground_ratio: 0.85,
    });

    const mockMesh: GeneratedMeshResult = {
      job_id: 'job-abc',
      mode: 'colab',
      model_name: 'triposr',
      raw_mesh_url: '/api/files/raw_meshes/job-abc_raw.glb',
      raw_mesh_format: 'glb',
      file_size_bytes: 2_500_000,
    };
    req.flush(mockMesh);
    fixture.detectChanges();

    expect(emitted.length).toBe(1);
    expect(emitted[0].raw_mesh_url).toBe('/api/files/raw_meshes/job-abc_raw.glb');
  });

  it('shows dismissible error banner when Colab worker returns HTTP 503', () => {
    localStorage.setItem(COLAB_URL_STORAGE_KEY, 'https://expired.gradio.live');

    const fixture = TestBed.createComponent(GpuGeneratorPanelComponent);
    fixture.componentRef.setInput('processedImage', sampleImage);
    fixture.detectChanges();

    const generateBtn = fixture.nativeElement.querySelector(
      '.generate-btn',
    ) as HTMLButtonElement;
    generateBtn.click();

    const req = httpMock.expectOne('/api/generate');
    req.flush(
      { detail: 'Could not reach your Colab GPU worker.' },
      { status: 503, statusText: 'Service Unavailable' },
    );
    fixture.detectChanges();

    const banner = fixture.nativeElement.querySelector('.gen-error');
    expect(banner?.textContent).toContain('Could not reach your Colab GPU worker.');
  });
});
