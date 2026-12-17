"""Unit tests for RemoveBackgroundUseCase using fake ports."""

import asyncio
from pathlib import Path

import pytest

from app.application.use_cases.remove_background_use_case import RemoveBackgroundUseCase
from app.domain.exceptions import ImageTooLargeError, InvalidImageError
from app.domain.ports.outbound.background_remover import BackgroundRemover
from app.domain.ports.outbound.file_storage import FileStorage


class FakeBackgroundRemover(BackgroundRemover):
    def __init__(self) -> None:
        self.calls: list[tuple[bytes, bool, int]] = []

    def process_image(
        self,
        image_bytes: bytes,
        remove_bg: bool = True,
        max_side: int = 1024,
    ) -> tuple[bytes, bytes, int, int]:
        self.calls.append((image_bytes, remove_bg, max_side))
        return b"orig-png", b"cutout-png", 800, 600


class FakeFileStorage(FileStorage):
    def __init__(self) -> None:
        self.saved: dict[str, bytes] = {}

    def save_bytes(self, subfolder: str, filename: str, data: bytes) -> str:
        key = f"{subfolder}/{filename}"
        self.saved[key] = data
        return key

    def get_file_path(self, subfolder: str, filename: str) -> Path | None:
        return None


def test_rejects_unsupported_extension() -> None:
    use_case = RemoveBackgroundUseCase(FakeBackgroundRemover(), FakeFileStorage())

    with pytest.raises(InvalidImageError):
        asyncio.run(use_case.execute("malware.exe", b"1234", remove_bg=True))

    with pytest.raises(InvalidImageError):
        asyncio.run(use_case.execute("animation.gif", b"1234", remove_bg=True))


def test_rejects_empty_or_oversized_file() -> None:
    use_case = RemoveBackgroundUseCase(
        FakeBackgroundRemover(),
        FakeFileStorage(),
        max_upload_bytes=1024,
    )

    with pytest.raises(InvalidImageError):
        asyncio.run(use_case.execute("photo.jpg", b"", remove_bg=True))

    with pytest.raises(ImageTooLargeError):
        asyncio.run(use_case.execute("photo.jpg", b"x" * 1025, remove_bg=True))


def test_orchestrates_processing_and_saves_outputs() -> None:
    remover = FakeBackgroundRemover()
    storage = FakeFileStorage()
    use_case = RemoveBackgroundUseCase(remover, storage)

    result = asyncio.run(
        use_case.execute("chair_photo.JPG", b"raw-jpeg-bytes", remove_bg=True)
    )

    assert len(remover.calls) == 1
    assert remover.calls[0] == (b"raw-jpeg-bytes", True, 1024)
    assert result.original_filename == "chair_photo.JPG"
    assert result.width == 800
    assert result.height == 600
    assert result.bg_removed is True
    assert result.original_path == f"uploads/{result.job_id}_original.png"
    assert result.cutout_path == f"cutouts/{result.job_id}_cutout.png"
    assert storage.saved[result.original_path] == b"orig-png"
    assert storage.saved[result.cutout_path] == b"cutout-png"
