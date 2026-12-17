"""Application use case for image validation, CPU background removal, and storage."""

import asyncio
from pathlib import Path
import uuid

from app.domain.exceptions import ImageTooLargeError, InvalidImageError
from app.domain.models.image_prep import ProcessedImageResult
from app.domain.ports.outbound.background_remover import BackgroundRemover
from app.domain.ports.outbound.file_storage import FileStorage

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
DEFAULT_MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
DEFAULT_MAX_SIDE = 1024


class RemoveBackgroundUseCase:
    """Validate an uploaded image, process it off the event loop, and persist outputs."""

    def __init__(
        self,
        background_remover: BackgroundRemover,
        file_storage: FileStorage,
        max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES,
        max_side: int = DEFAULT_MAX_SIDE,
    ) -> None:
        self._background_remover = background_remover
        self._file_storage = file_storage
        self._max_upload_bytes = max_upload_bytes
        self._max_side = max_side

    async def execute(
        self,
        filename: str,
        image_bytes: bytes,
        remove_bg: bool = True,
    ) -> ProcessedImageResult:
        clean_name = Path(filename).name if filename else ""
        extension = Path(clean_name).suffix.lower()
        if not clean_name or extension not in ALLOWED_IMAGE_EXTENSIONS:
            raise InvalidImageError(
                "Unsupported image format. Allowed formats: .jpg, .jpeg, .png, .webp."
            )

        if not image_bytes:
            raise InvalidImageError("Uploaded image file is empty.")

        if len(image_bytes) > self._max_upload_bytes:
            max_mb = self._max_upload_bytes // (1024 * 1024)
            raise ImageTooLargeError(
                f"Uploaded image exceeds the maximum allowed size of {max_mb} MB."
            )

        original_png, cutout_png, width, height = await asyncio.to_thread(
            self._background_remover.process_image,
            image_bytes,
            remove_bg,
            self._max_side,
        )

        job_id = uuid.uuid4().hex
        original_path = self._file_storage.save_bytes(
            "uploads", f"{job_id}_original.png", original_png
        )
        cutout_path = self._file_storage.save_bytes(
            "cutouts", f"{job_id}_cutout.png", cutout_png
        )

        return ProcessedImageResult(
            job_id=job_id,
            original_filename=clean_name,
            original_path=original_path,
            cutout_path=cutout_path,
            width=width,
            height=height,
            bg_removed=remove_bg,
        )
