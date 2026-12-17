"""Outbound port for CPU image resizing and background removal."""

from abc import ABC, abstractmethod


class BackgroundRemover(ABC):
    """Abstract interface for normalizing an image and producing a transparent cutout."""

    @abstractmethod
    def process_image(
        self,
        image_bytes: bytes,
        remove_bg: bool = True,
        max_side: int = 1024,
    ) -> tuple[bytes, bytes, int, int]:
        """Process raw image bytes and return (original_png, cutout_png, width, height)."""
