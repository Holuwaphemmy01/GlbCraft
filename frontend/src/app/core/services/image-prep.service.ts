import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ProcessedImageResult } from '../models/image-prep.models';

@Injectable({
  providedIn: 'root',
})
export class ImagePrepService {
  private readonly http = inject(HttpClient);

  removeBackground(file: File, removeBg: boolean): Observable<ProcessedImageResult> {
    const formData = new FormData();
    formData.append('file', file, file.name);
    formData.append('remove_bg', String(removeBg));
    return this.http.post<ProcessedImageResult>('/api/remove-bg', formData);
  }
}
