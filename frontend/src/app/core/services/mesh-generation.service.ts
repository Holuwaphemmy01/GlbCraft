import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import {
  GeneratedMeshResult,
  GenerateMeshRequest,
} from '../models/mesh-generation.models';

@Injectable({
  providedIn: 'root',
})
export class MeshGenerationService {
  private readonly http = inject(HttpClient);

  generateMesh(payload: GenerateMeshRequest): Observable<GeneratedMeshResult> {
    return this.http.post<GeneratedMeshResult>('/api/generate', payload);
  }
}
