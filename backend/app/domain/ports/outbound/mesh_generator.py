"""Outbound port for cloud or remote 3D mesh generation providers."""

from abc import ABC, abstractmethod
from pathlib import Path


class MeshGenerator(ABC):
    """Abstract interface for generating a raw 3D mesh (.glb or .obj) from a cutout image."""

    @abstractmethod
    def generate(
        self,
        image_path: Path,
        model_name: str,
        hf_token: str | None = None,
        custom_url: str | None = None,
        mc_resolution: int = 256,
        foreground_ratio: float = 0.85,
    ) -> tuple[bytes, str]:
        """Generate a 3D mesh and return (mesh_bytes, file_extension) where extension is 'glb' or 'obj'."""
