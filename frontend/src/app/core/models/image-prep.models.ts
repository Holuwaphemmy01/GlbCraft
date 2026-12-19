export interface ProcessedImageResult {
  job_id: string;
  original_filename: string;
  original_url: string;
  cutout_url: string;
  width: number;
  height: number;
  bg_removed: boolean;
}
