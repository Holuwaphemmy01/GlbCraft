"""Inbound HTTP adapter for Cloud GPU 3D mesh generation (POST /api/generate)."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.adapters.inbound.api.generation_schemas import (
    GenerateMeshRequest,
    GenerateMeshResponse,
)
from app.application.use_cases.generate_mesh_use_case import GenerateMeshUseCase
from app.domain.exceptions import (
    CutoutNotFoundError,
    GpuProviderBusyError,
    InvalidGpuUrlError,
    MeshGenerationError,
)
from app.domain.models.user import User
from app.infrastructure.dependencies import (
    get_current_user,
    get_generate_mesh_use_case,
)

router = APIRouter(prefix="/api", tags=["3D Generation"])


@router.post(
    "/generate",
    status_code=status.HTTP_200_OK,
    response_model=GenerateMeshResponse,
)
async def generate_mesh(
    payload: GenerateMeshRequest,
    _current_user: User = Depends(get_current_user),
    use_case: GenerateMeshUseCase = Depends(get_generate_mesh_use_case),
) -> GenerateMeshResponse:
    """Generate a raw 3D mesh (.glb or .obj) from a previously prepared cutout."""
    try:
        result = await use_case.execute(
            job_id=payload.job_id,
            mode=payload.mode,
            model_name=payload.model_name,
            hf_token=payload.hf_token,
            custom_url=payload.custom_url,
            mc_resolution=payload.mc_resolution,
            foreground_ratio=payload.foreground_ratio,
        )
    except InvalidGpuUrlError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except CutoutNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except GpuProviderBusyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except MeshGenerationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return GenerateMeshResponse(
        job_id=result.job_id,
        mode=result.mode,
        model_name=result.model_name,
        raw_mesh_url=f"/api/files/raw_meshes/{result.raw_mesh_filename}",
        raw_mesh_format=result.raw_mesh_format,
        file_size_bytes=result.file_size_bytes,
    )
