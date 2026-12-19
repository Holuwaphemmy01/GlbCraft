export type GpuMode = 'colab' | 'hf_space';
export type GpuModelName = 'triposr' | 'trellis';

export interface GenerateMeshRequest {
  job_id: string;
  mode: GpuMode;
  model_name: GpuModelName;
  custom_url?: string | null;
  hf_token?: string | null;
  mc_resolution?: number;
  foreground_ratio?: number;
}

export interface GeneratedMeshResult {
  job_id: string;
  mode: GpuMode;
  model_name: GpuModelName;
  raw_mesh_url: string;
  raw_mesh_format: string;
  file_size_bytes: number;
}
