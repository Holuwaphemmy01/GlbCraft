"""Application use case for generating and persisting raw 3D meshes from cutouts."""

import asyncio

from app.domain.exceptions import CutoutNotFoundError, MeshGenerationError
from app.domain.models.mesh_generation import GeneratedMeshResult
from app.domain.ports.outbound.file_storage import FileStorage
from app.domain.ports.outbound.mesh_generator import MeshGenerator

SUPPORTED_MODELS = {"triposr", "trellis"}
SUPPORTED_MESH_FORMATS = {"glb", "obj"}


class GenerateMeshUseCase:
    """Validate cutout existence, invoke a 3D mesh generator off-thread, and persist the raw mesh."""

    def __init__(
        self,
        file_storage: FileStorage,
        mesh_generator: MeshGenerator,
    ) -> None:
        self._file_storage = file_storage
        self._mesh_generator = mesh_generator

    async def execute(
        self,
        job_id: str,
        mode: str = "hf_space",
        model_name: str = "triposr",
        hf_token: str | None = None,
        custom_url: str | None = None,
    ) -> GeneratedMeshResult:
        if model_name not in SUPPORTED_MODELS:
            raise MeshGenerationError(
                f"Unsupported model '{model_name}'. Expected 'triposr' or 'trellis'."
            )

        cutout_filename = f"{job_id}_cutout.png"
        cutout_path = self._file_storage.get_file_path("cutouts", cutout_filename)
        if cutout_path is None:
            raise CutoutNotFoundError(
                f"Prepared cutout for job '{job_id}' was not found. Upload an image first."
            )

        mesh_bytes, raw_ext = await asyncio.to_thread(
            self._mesh_generator.generate,
            cutout_path,
            model_name,
            hf_token,
            custom_url,
        )

        mesh_format = raw_ext.lower().lstrip(".")
        if mesh_format not in SUPPORTED_MESH_FORMATS:
            raise MeshGenerationError(
                f"Unsupported mesh format returned by provider: '{raw_ext}'."
            )

        raw_mesh_filename = f"{job_id}_raw.{mesh_format}"
        self._file_storage.save_bytes("raw_meshes", raw_mesh_filename, mesh_bytes)

        return GeneratedMeshResult(
            job_id=job_id,
            mode=mode,
            model_name=model_name,
            raw_mesh_filename=raw_mesh_filename,
            raw_mesh_format=mesh_format,
            file_size_bytes=len(mesh_bytes),
        )
