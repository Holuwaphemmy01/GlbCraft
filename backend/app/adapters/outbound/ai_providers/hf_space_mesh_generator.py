"""Hugging Face Spaces outbound adapter implementing the MeshGenerator port."""

import gc
import inspect
from pathlib import Path
from typing import Any

from gradio_client import Client, handle_file

from app.domain.exceptions import GpuProviderBusyError, MeshGenerationError
from app.domain.ports.outbound.mesh_generator import MeshGenerator

HF_SPACE_MAP: dict[str, str] = {
    "triposr": "stabilityai/TripoSR",
    "trellis": "microsoft/TRELLIS",
}

BUSY_ERROR_MESSAGE = (
    "The free Hugging Face Space is currently busy or rate-limited. "
    "Try again shortly or switch to Mode 2 (Free Google Colab T4 GPU)."
)

_BUSY_KEYWORDS = (
    "queue",
    "zerogpu",
    "quota",
    "rate limit",
    "429",
    "too many requests",
    "timeout",
    "timed out",
    "busy",
    "sleeping",
    "paused",
    "503",
    "504",
    "connection",
    "temporarily unavailable",
)


class HfSpaceMeshGenerator(MeshGenerator):
    """Calls free MIT-licensed Hugging Face Spaces (TripoSR / TRELLIS) via gradio_client."""

    @staticmethod
    def _create_client(space_id: str, hf_token: str | None) -> Client:
        token = hf_token.strip() if hf_token and hf_token.strip() else None
        params = inspect.signature(Client.__init__).parameters
        kwargs: dict[str, Any] = {}
        if token is not None:
            if "token" in params:
                kwargs["token"] = token
            elif "hf_token" in params:
                kwargs["hf_token"] = token
        return Client(space_id, **kwargs)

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
        # Prefer .glb over .obj when both are returned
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
    def _is_busy_error(exc: Exception) -> bool:
        if isinstance(exc, (TimeoutError, ConnectionError, OSError)):
            return True
        message = str(exc).lower()
        return any(keyword in message for keyword in _BUSY_KEYWORDS)

    def _run_space(self, client: Client, model_name: str, image_path: Path) -> Any:
        file_input = handle_file(str(image_path))
        if model_name == "triposr":
            return client.predict(
                file_input,
                256,
                api_name="/generate",
            )
        if model_name == "trellis":
            return client.predict(
                file_input,
                api_name="/image_to_3d",
            )
        raise MeshGenerationError(f"Unsupported Hugging Face model: {model_name}")

    def generate(
        self,
        image_path: Path,
        model_name: str,
        hf_token: str | None = None,
        custom_url: str | None = None,
        mc_resolution: int = 256,
        foreground_ratio: float = 0.85,
    ) -> tuple[bytes, str]:
        space_id = HF_SPACE_MAP.get(model_name)
        if space_id is None:
            raise MeshGenerationError(
                f"Unsupported model '{model_name}'. Expected one of: {', '.join(HF_SPACE_MAP)}."
            )

        temp_paths: list[Path] = []
        try:
            try:
                client = self._create_client(space_id, hf_token)
                raw_output = self._run_space(client, model_name, image_path)
            except (GpuProviderBusyError, MeshGenerationError):
                raise
            except Exception as exc:
                if self._is_busy_error(exc):
                    raise GpuProviderBusyError(BUSY_ERROR_MESSAGE) from exc
                raise MeshGenerationError(
                    f"Hugging Face Space '{space_id}' failed during 3D generation: {exc}"
                ) from exc

            temp_paths = self._extract_mesh_paths(raw_output)
            mesh_file = next((p for p in temp_paths if p.exists() and p.is_file()), None)
            if mesh_file is None:
                raise MeshGenerationError(
                    f"Hugging Face Space '{space_id}' did not return a readable .glb or .obj mesh."
                )

            mesh_bytes = mesh_file.read_bytes()
            if not mesh_bytes:
                raise MeshGenerationError(
                    f"Hugging Face Space '{space_id}' returned an empty mesh file."
                )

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
