"""Local filesystem implementation of the FileStorage outbound port."""

from pathlib import Path
import re

from app.domain.ports.outbound.file_storage import FileStorage

_SAFE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9._-]+$")


class LocalFileStorage(FileStorage):
    """Stores and resolves artifact files safely inside the configured workspace directory."""

    def __init__(self, base_dir: Path) -> None:
        self._base_dir = base_dir.resolve()

    def _validate_segment(self, value: str, label: str) -> str:
        if (
            not value
            or value in {".", ".."}
            or "/" in value
            or "\\" in value
            or not _SAFE_SEGMENT_RE.match(value)
        ):
            raise ValueError(f"Invalid {label}: {value!r}")
        return value

    def _resolve_safe_path(self, subfolder: str, filename: str) -> Path:
        safe_sub = self._validate_segment(subfolder, "subfolder")
        safe_name = self._validate_segment(filename, "filename")
        target_dir = (self._base_dir / safe_sub).resolve()
        target_file = (target_dir / safe_name).resolve()

        if self._base_dir not in target_dir.parents:
            raise ValueError("Resolved subfolder escapes workspace root.")
        if target_dir not in target_file.parents:
            raise ValueError("Resolved filename escapes target subfolder.")
        return target_file

    def save_bytes(self, subfolder: str, filename: str, data: bytes) -> str:
        target_file = self._resolve_safe_path(subfolder, filename)
        target_file.parent.mkdir(parents=True, exist_ok=True)
        target_file.write_bytes(data)
        return f"{subfolder}/{filename}"

    def get_file_path(self, subfolder: str, filename: str) -> Path | None:
        try:
            target_file = self._resolve_safe_path(subfolder, filename)
        except ValueError:
            return None

        if not target_file.exists() or not target_file.is_file():
            return None
        return target_file
