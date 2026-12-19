"""Domain model for raw 3D mesh generation outputs (zero framework imports)."""

from dataclasses import dataclass


@dataclass
class GeneratedMeshResult:
    """Result metadata for a raw 3D mesh generated from a prepared cutout."""

    job_id: str
    mode: str
    model_name: str
    raw_mesh_filename: str
    raw_mesh_format: str
    file_size_bytes: int
