"""Low-RAM CPU background removal adapter using Pillow and rembg (u2netp)."""

import gc
import io
import threading
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError
import rembg

from app.domain.exceptions import InvalidImageError
from app.domain.ports.outbound.background_remover import BackgroundRemover


class RembgBackgroundRemover(BackgroundRemover):
    """CPU-only image normalizer and background remover tuned for 8 GB RAM hosts."""

    def __init__(self, model_name: str = "u2netp") -> None:
        self._model_name = model_name
        self._session: Any | None = None
        self._session_lock = threading.Lock()

    def _get_session(self) -> Any:
        if self._session is None:
            with self._session_lock:
                if self._session is None:
                    self._session = rembg.new_session(
                        self._model_name,
                        providers=["CPUExecutionProvider"],
                    )
        return self._session

    @staticmethod
    def _encode_png(image: Image.Image) -> bytes:
        buffer = io.BytesIO()
        try:
            image.save(buffer, format="PNG")
            return buffer.getvalue()
        finally:
            buffer.close()

    def process_image(
        self,
        image_bytes: bytes,
        remove_bg: bool = True,
        max_side: int = 1024,
    ) -> tuple[bytes, bytes, int, int]:
        raw_buffer = io.BytesIO(image_bytes)
        opened_img: Image.Image | None = None
        transposed_img: Image.Image | None = None
        rgba_img: Image.Image | None = None
        resized_img: Image.Image | None = None
        cutout_img: Image.Image | None = None

        try:
            try:
                opened_img = Image.open(raw_buffer)
                opened_img.load()
            except (UnidentifiedImageError, OSError, ValueError) as exc:
                raise InvalidImageError("Uploaded file is not a valid image.") from exc

            transposed_img = ImageOps.exif_transpose(opened_img)
            rgba_img = transposed_img.convert("RGBA")

            width, height = rgba_img.size
            if max(width, height) > max_side:
                scale = max_side / float(max(width, height))
                new_size = (
                    max(1, round(width * scale)),
                    max(1, round(height * scale)),
                )
                resized_img = rgba_img.resize(new_size, Image.Resampling.LANCZOS)
            else:
                resized_img = rgba_img

            final_width, final_height = resized_img.size
            original_png_bytes = self._encode_png(resized_img)

            if remove_bg:
                session = self._get_session()
                removed = rembg.remove(resized_img, session=session)
                if isinstance(removed, Image.Image):
                    cutout_img = removed.convert("RGBA")
                    cutout_png_bytes = self._encode_png(cutout_img)
                elif isinstance(removed, (bytes, bytearray)):
                    cutout_png_bytes = bytes(removed)
                else:
                    raise InvalidImageError("Unexpected output from background remover.")
            else:
                cutout_png_bytes = original_png_bytes

            return original_png_bytes, cutout_png_bytes, final_width, final_height
        finally:
            for img in (cutout_img, resized_img, rgba_img, transposed_img, opened_img):
                if img is not None:
                    try:
                        img.close()
                    except Exception:
                        pass
            raw_buffer.close()
            gc.collect()
