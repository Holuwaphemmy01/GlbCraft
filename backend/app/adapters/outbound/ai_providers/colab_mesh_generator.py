"""Google Colab T4 GPU worker outbound adapter implementing the MeshGenerator port."""

import gc
import inspect
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from gradio_client import Client, handle_file

from app.domain.exceptions import (
    GpuProviderBusyError,
    InvalidGpuUrlError,
    MeshGenerationError,
)
from app.domain.ports.outbound.mesh_generator import MeshGenerator

COLAB_CLIENT_TIMEOUT_SECONDS = 300.0
COLAB_UNREACHABLE_MESSAGE = (
    "Could not reach your Colab GPU worker. Make sure the Colab tab is still running "
    "and paste the latest gradio.live URL."
)


class ColabMeshGenerator(MeshGenerator):
    """Calls the user's free Google Colab T4 Gradio worker via gradio_client."""

    @staticmethod
    def validate_and_normalize_url(custom_url: str | None) -> str:
        if not custom_url or not custom_url.strip():
            raise InvalidGpuUrlError(
                "A valid Colab Gradio URL (http:// or https://) is required for Colab mode."
            )

        normalized = custom_url.strip().rstrip("/")
        parsed = urlparse(normalized)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise InvalidGpuUrlError(
                "Invalid Colab GPU URL. Please paste a full http:// or https:// gradio.live URL."
            )
        return normalized

    @staticmethod
    def _extract_mesh_paths(result: Any) -> list[Path]:
        """Recursively collect candidate .glb / .obj file paths from Gradio outputs."""
        found: list[Path] = []

        def _walk(node: Any) -> None:
            if isinstance(node, Path):
                if node.suffix.lower() in {".glb", ".obj"}:
                    found.append(node)
                return
            if isinstance(node, str):
                candidate = Path(node)
                if candidate.suffix.lower() in {".glb", ".obj"}:
                    found.append(candidate)
                return
            if isinstance(node, dict):
                for key in ("path", "value", "file", "name", "url"):
                    if key in node:
                        _walk(node[key])
                for value in node.values():
                    if isinstance(value, (dict, list, tuple)):
                        _walk(value)
                return
            if isinstance(node, (list, tuple)):
                for item in node:
                    _walk(item)

        _walk(result)
        found.sort(key=lambda p: (0 if p.suffix.lower() == ".glb" else 1))
        return found

    @staticmethod
    def _detect_extension(path: Path, data: bytes) -> str:
        suffix = path.suffix.lower().lstrip(".")
        if suffix in {"glb", "obj"}:
            return suffix
        if data[:4] == b"glTF":
            return "glb"
        return "obj"

    @staticmethod
    def _create_client(worker_url: str) -> Client:
        params = inspect.signature(Client.__init__).parameters
        kwargs: dict[str, Any] = {}
        if "httpx_kwargs" in params:
            kwargs["httpx_kwargs"] = {"timeout": COLAB_CLIENT_TIMEOUT_SECONDS}
        return Client(worker_url, **kwargs)

    def generate(
        self,
        image_path: Path,
        model_name: str,
        hf_token: str | None = None,
        custom_url: str | None = None,
        mc_resolution: int = 256,
        foreground_ratio: float = 0.85,
    ) -> tuple[bytes, str]:
        worker_url = self.validate_and_normalize_url(custom_url)
        temp_paths: list[Path] = []

        try:
            try:
                client = self._create_client(worker_url)
                raw_output = client.predict(
                    handle_file(str(image_path)),
                    mc_resolution,
                    foreground_ratio,
                    api_name="/predict",
                )
            except (InvalidGpuUrlError, GpuProviderBusyError, MeshGenerationError):
                raise
            except Exception as exc:
                raise GpuProviderBusyError(COLAB_UNREACHABLE_MESSAGE) from exc

            temp_paths = self._extract_mesh_paths(raw_output)
            mesh_file = next((p for p in temp_paths if p.exists() and p.is_file()), None)
            if mesh_file is None:
                raise MeshGenerationError(
                    "Colab GPU worker did not return a readable .glb or .obj mesh file."
                )

            mesh_bytes = mesh_file.read_bytes()
            if not mesh_bytes:
                raise MeshGenerationError("Colab GPU worker returned an empty mesh file.")

            ext = self._detect_extension(mesh_file, mesh_bytes)
            return mesh_bytes, ext
        finally:
            for path in temp_paths:
                try:
                    if path.exists() and path.is_file():
                        path.unlink()
                except OSError:
                    pass
            gc.collect()
