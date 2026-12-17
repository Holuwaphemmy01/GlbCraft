"""Domain model for preprocessed image and cutout outputs (zero framework imports)."""

from dataclasses import dataclass


@dataclass
class ProcessedImageResult:
    """Result of normalizing an uploaded image and optionally removing its background."""

    job_id: str
    original_filename: str
    original_path: str
    cutout_path: str
    width: int
    height: int
    bg_removed: bool
