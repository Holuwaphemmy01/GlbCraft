"""Outbound port for local or remote artifact file storage."""

from abc import ABC, abstractmethod
from pathlib import Path


class FileStorage(ABC):
    """Abstract interface for storing and retrieving workspace artifact files."""

    @abstractmethod
    def save_bytes(self, subfolder: str, filename: str, data: bytes) -> str:
        """Persist bytes under subfolder/filename and return the stored relative path."""

    @abstractmethod
    def get_file_path(self, subfolder: str, filename: str) -> Path | None:
        """Resolve a stored file path if it exists and is safe, or return None."""
