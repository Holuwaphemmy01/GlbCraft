"""Inbound HTTP adapter for CPU background removal and safe workspace image serving."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.application.use_cases.remove_background_use_case import RemoveBackgroundUseCase
from app.domain.exceptions import ImageTooLargeError, InvalidImageError
from app.domain.models.user import User
from app.domain.ports.outbound.file_storage import FileStorage
from app.infrastructure.dependencies import (
    get_current_user,
    get_file_storage,
    get_remove_background_use_case,
)

ALLOWED_FILE_SUBFOLDERS = {"uploads", "cutouts", "raw_meshes"}

MEDIA_TYPE_BY_SUFFIX = {
    ".png": "image/png",
    ".glb": "model/gltf-binary",
    ".obj": "text/plain",
}

router = APIRouter(prefix="/api", tags=["Image Processing"])


class RemoveBgResponse(BaseModel):
    job_id: str
    original_filename: str
    original_url: str
    cutout_url: str
    width: int
    height: int
    bg_removed: bool


@router.post(
    "/remove-bg",
    status_code=status.HTTP_200_OK,
    response_model=RemoveBgResponse,
)
async def remove_background(
    file: UploadFile = File(...),
    remove_bg: bool = Form(True),
    _current_user: User = Depends(get_current_user),
    use_case: RemoveBackgroundUseCase = Depends(get_remove_background_use_case),
) -> RemoveBgResponse:
    """Normalize an uploaded image and optionally remove its background on CPU."""
    image_bytes = await file.read()
    try:
        result = await use_case.execute(
            filename=file.filename or "",
            image_bytes=image_bytes,
            remove_bg=remove_bg,
        )
    except InvalidImageError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except ImageTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(exc),
        ) from exc
    finally:
        await file.close()

    return RemoveBgResponse(
        job_id=result.job_id,
        original_filename=result.original_filename,
        original_url=f"/api/files/{result.original_path}",
        cutout_url=f"/api/files/{result.cutout_path}",
        width=result.width,
        height=result.height,
        bg_removed=result.bg_removed,
    )


@router.get("/files/{subfolder}/{filename}")
async def serve_workspace_image(
    subfolder: str,
    filename: str,
    file_storage: FileStorage = Depends(get_file_storage),
) -> FileResponse:
    """Safely serve processed original and cutout images from allowed subfolders."""
    if subfolder not in ALLOWED_FILE_SUBFOLDERS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requested folder is not accessible.",
        )

    file_path = file_storage.get_file_path(subfolder, filename)
    if file_path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found.",
        )

    media_type = MEDIA_TYPE_BY_SUFFIX.get(file_path.suffix.lower())
    return FileResponse(path=file_path, media_type=media_type)
