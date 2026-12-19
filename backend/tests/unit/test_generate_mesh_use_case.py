"""Unit tests for GenerateMeshUseCase using fake FileStorage and MeshGenerator ports."""

import asyncio
from pathlib import Path

import pytest

from app.application.use_cases.generate_mesh_use_case import GenerateMeshUseCase
from app.domain.exceptions import CutoutNotFoundError, GpuProviderBusyError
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
        self.calls: list[tuple[Path, str, str | None, str | None]] = []

    def generate(
        self,
        image_path: Path,
        model_name: str,
        hf_token: str | None = None,
        custom_url: str | None = None,
    ) -> tuple[bytes, str]:
        self.calls.append((image_path, model_name, hf_token, custom_url))
        if self._error is not None:
            raise self._error
        return self._response


def test_raises_cutout_not_found_when_job_cutout_missing() -> None:
    use_case = GenerateMeshUseCase(FakeFileStorage(None), FakeMeshGenerator())

    with pytest.raises(CutoutNotFoundError):
        asyncio.run(use_case.execute(job_id="missing-job", model_name="triposr"))


def test_generates_and_saves_raw_glb_mesh(tmp_path: Path) -> None:
    cutout_file = tmp_path / "job123_cutout.png"
    cutout_file.write_bytes(b"fake-png")

    storage = FakeFileStorage(existing_cutout=cutout_file)
    generator = FakeMeshGenerator(response=(b"glTF\x02\x00\x00\x00mesh", "glb"))
    use_case = GenerateMeshUseCase(storage, generator)

    result = asyncio.run(
        use_case.execute(
            job_id="job123",
            mode="hf_space",
            model_name="trellis",
            hf_token="hf_test_token",
        )
    )

    assert len(generator.calls) == 1
    assert generator.calls[0] == (cutout_file, "trellis", "hf_test_token", None)
    assert result.job_id == "job123"
    assert result.mode == "hf_space"
    assert result.model_name == "trellis"
    assert result.raw_mesh_filename == "job123_raw.glb"
    assert result.raw_mesh_format == "glb"
    assert result.file_size_bytes == len(b"glTF\x02\x00\x00\x00mesh")
    assert storage.saved["raw_meshes/job123_raw.glb"] == b"glTF\x02\x00\x00\x00mesh"


def test_propagates_gpu_provider_busy_error(tmp_path: Path) -> None:
    cutout_file = tmp_path / "job999_cutout.png"
    cutout_file.write_bytes(b"fake-png")

    storage = FakeFileStorage(existing_cutout=cutout_file)
    generator = FakeMeshGenerator(
        error=GpuProviderBusyError("Space busy — switch to Mode 2.")
    )
    use_case = GenerateMeshUseCase(storage, generator)

    with pytest.raises(GpuProviderBusyError, match="Mode 2"):
        asyncio.run(use_case.execute(job_id="job999", model_name="triposr"))
