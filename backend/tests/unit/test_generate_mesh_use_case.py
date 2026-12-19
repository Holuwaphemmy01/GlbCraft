"""Unit tests for GenerateMeshUseCase and ColabMeshGenerator URL validation."""

import asyncio
from pathlib import Path

import pytest

from app.adapters.outbound.ai_providers.colab_mesh_generator import ColabMeshGenerator
from app.application.use_cases.generate_mesh_use_case import GenerateMeshUseCase
from app.domain.exceptions import (
    CutoutNotFoundError,
    GpuProviderBusyError,
    InvalidGpuUrlError,
)
from app.domain.ports.outbound.file_storage import FileStorage
from app.domain.ports.outbound.mesh_generator import MeshGenerator


class FakeFileStorage(FileStorage):
    def __init__(self, existing_cutout: Path | None = None) -> None:
        self._existing_cutout = existing_cutout
        self.saved: dict[str, bytes] = {}

    def save_bytes(self, subfolder: str, filename: str, data: bytes) -> str:
        key = f"{subfolder}/{filename}"
        self.saved[key] = data
        return key

    def get_file_path(self, subfolder: str, filename: str) -> Path | None:
        if subfolder == "cutouts" and self._existing_cutout is not None:
            if self._existing_cutout.name == filename:
                return self._existing_cutout
        return None


class FakeMeshGenerator(MeshGenerator):
    def __init__(
        self,
        response: tuple[bytes, str] = (b"glTF-raw-mesh-bytes", "glb"),
        error: Exception | None = None,
    ) -> None:
        self._response = response
        self._error = error
        self.calls: list[tuple[Path, str, str | None, str | None, int, float]] = []

    def generate(
        self,
        image_path: Path,
        model_name: str,
        hf_token: str | None = None,
        custom_url: str | None = None,
        mc_resolution: int = 256,
        foreground_ratio: float = 0.85,
    ) -> tuple[bytes, str]:
        self.calls.append(
            (image_path, model_name, hf_token, custom_url, mc_resolution, foreground_ratio)
        )
        if self._error is not None:
            raise self._error
        return self._response


def test_raises_cutout_not_found_when_job_cutout_missing() -> None:
    use_case = GenerateMeshUseCase(
        FakeFileStorage(None),
        {"colab": FakeMeshGenerator(), "hf_space": FakeMeshGenerator()},
    )

    with pytest.raises(CutoutNotFoundError):
        asyncio.run(use_case.execute(job_id="missing-job", mode="colab"))


def test_routes_hf_space_and_saves_raw_glb_mesh(tmp_path: Path) -> None:
    cutout_file = tmp_path / "job123_cutout.png"
    cutout_file.write_bytes(b"fake-png")

    storage = FakeFileStorage(existing_cutout=cutout_file)
    hf_gen = FakeMeshGenerator(response=(b"glTF\x02\x00\x00\x00mesh", "glb"))
    colab_gen = FakeMeshGenerator()
    use_case = GenerateMeshUseCase(
        storage,
        {"colab": colab_gen, "hf_space": hf_gen},
    )

    result = asyncio.run(
        use_case.execute(
            job_id="job123",
            mode="hf_space",
            model_name="trellis",
            hf_token="hf_test_token",
        )
    )

    assert len(colab_gen.calls) == 0
    assert len(hf_gen.calls) == 1
    assert hf_gen.calls[0] == (cutout_file, "trellis", "hf_test_token", None, 256, 0.85)
    assert result.raw_mesh_filename == "job123_raw.glb"
    assert storage.saved["raw_meshes/job123_raw.glb"] == b"glTF\x02\x00\x00\x00mesh"


def test_routes_colab_mode_with_resolution_and_url(tmp_path: Path) -> None:
    cutout_file = tmp_path / "job555_cutout.png"
    cutout_file.write_bytes(b"fake-png")

    storage = FakeFileStorage(existing_cutout=cutout_file)
    colab_gen = FakeMeshGenerator(response=(b"glTF\x02\x00\x00\x00colab", "glb"))
    hf_gen = FakeMeshGenerator()
    use_case = GenerateMeshUseCase(
        storage,
        {"colab": colab_gen, "hf_space": hf_gen},
    )

    result = asyncio.run(
        use_case.execute(
            job_id="job555",
            mode="colab",
            custom_url="https://demo1234.gradio.live/",
            mc_resolution=320,
            foreground_ratio=0.9,
        )
    )

    assert len(hf_gen.calls) == 0
    assert len(colab_gen.calls) == 1
    assert colab_gen.calls[0] == (
        cutout_file,
        "triposr",
        None,
        "https://demo1234.gradio.live/",
        320,
        0.9,
    )
    assert result.mode == "colab"
    assert result.raw_mesh_filename == "job555_raw.glb"


def test_propagates_gpu_provider_busy_error(tmp_path: Path) -> None:
    cutout_file = tmp_path / "job999_cutout.png"
    cutout_file.write_bytes(b"fake-png")

    storage = FakeFileStorage(existing_cutout=cutout_file)
    generator = FakeMeshGenerator(
        error=GpuProviderBusyError("Space busy — switch to Mode 2.")
    )
    use_case = GenerateMeshUseCase(storage, {"hf_space": generator})

    with pytest.raises(GpuProviderBusyError, match="Mode 2"):
        asyncio.run(use_case.execute(job_id="job999", mode="hf_space"))


def test_colab_url_validation() -> None:
    assert (
        ColabMeshGenerator.validate_and_normalize_url("  https://abc.gradio.live/// ")
        == "https://abc.gradio.live"
    )
    with pytest.raises(InvalidGpuUrlError):
        ColabMeshGenerator.validate_and_normalize_url(None)
    with pytest.raises(InvalidGpuUrlError):
        ColabMeshGenerator.validate_and_normalize_url("   ")
    with pytest.raises(InvalidGpuUrlError):
        ColabMeshGenerator.validate_and_normalize_url("ftp://not-http.example")
    with pytest.raises(InvalidGpuUrlError):
        ColabMeshGenerator.validate_and_normalize_url("not-a-url")
