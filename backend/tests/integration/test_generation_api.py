"""Integration tests for POST /api/generate with mocked MeshGenerator adapter."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.adapters.outbound.ai_providers.hf_space_mesh_generator import BUSY_ERROR_MESSAGE
from app.adapters.outbound.storage.local_file_storage import LocalFileStorage
from app.domain.exceptions import GpuProviderBusyError
from app.domain.models.user import User
from app.domain.ports.outbound.mesh_generator import MeshGenerator
from app.infrastructure.dependencies import (
    get_current_user,
    get_file_storage,
    get_mesh_generator,
)
from app.main import create_app


class MockMeshGenerator(MeshGenerator):
    def __init__(
        self,
        mesh_bytes: bytes = b"glTF\x02\x00\x00\x00mock-glb-payload",
        ext: str = "glb",
        error: Exception | None = None,
    ) -> None:
        self._mesh_bytes = mesh_bytes
        self._ext = ext
        self._error = error

    def generate(
        self,
        image_path: Path,
        model_name: str,
        hf_token: str | None = None,
        custom_url: str | None = None,
    ) -> tuple[bytes, str]:
        if self._error is not None:
            raise self._error
        return self._mesh_bytes, self._ext


def test_generate_requires_authentication() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/generate",
        json={"job_id": "abc123", "mode": "hf_space", "model_name": "triposr"},
    )
    assert response.status_code == 401


def test_generate_saves_raw_glb_and_serves_via_files_endpoint(tmp_path: Path) -> None:
    app = create_app()
    fake_user = User(id="user-1", email="artist@glbcraft.dev", password_hash="hashed")
    storage = LocalFileStorage(tmp_path)
    storage.save_bytes("cutouts", "job42_cutout.png", b"fake-cutout-png")

    mock_payload = b"glTF\x02\x00\x00\x00binary-glb-data"
    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_file_storage] = lambda: storage
    app.dependency_overrides[get_mesh_generator] = lambda: MockMeshGenerator(
        mesh_bytes=mock_payload, ext="glb"
    )

    client = TestClient(app)
    response = client.post(
        "/api/generate",
        json={"job_id": "job42", "mode": "hf_space", "model_name": "triposr"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data == {
        "job_id": "job42",
        "mode": "hf_space",
        "model_name": "triposr",
        "raw_mesh_url": "/api/files/raw_meshes/job42_raw.glb",
        "raw_mesh_format": "glb",
        "file_size_bytes": len(mock_payload),
    }

    saved_file = tmp_path / "raw_meshes" / "job42_raw.glb"
    assert saved_file.exists()
    assert saved_file.read_bytes() == mock_payload

    mesh_resp = client.get(data["raw_mesh_url"])
    assert mesh_resp.status_code == 200
    assert mesh_resp.headers["content-type"].startswith("model/gltf-binary")
    assert mesh_resp.content == mock_payload


def test_generate_returns_404_when_cutout_missing(tmp_path: Path) -> None:
    app = create_app()
    fake_user = User(id="user-1", email="artist@glbcraft.dev", password_hash="hashed")
    storage = LocalFileStorage(tmp_path)

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_file_storage] = lambda: storage
    app.dependency_overrides[get_mesh_generator] = lambda: MockMeshGenerator()

    client = TestClient(app)
    response = client.post(
        "/api/generate",
        json={"job_id": "nonexistent", "mode": "hf_space", "model_name": "triposr"},
    )
    assert response.status_code == 404


def test_generate_returns_503_with_mode_2_hint_when_space_busy(tmp_path: Path) -> None:
    app = create_app()
    fake_user = User(id="user-1", email="artist@glbcraft.dev", password_hash="hashed")
    storage = LocalFileStorage(tmp_path)
    storage.save_bytes("cutouts", "job77_cutout.png", b"fake-cutout-png")

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_file_storage] = lambda: storage
    app.dependency_overrides[get_mesh_generator] = lambda: MockMeshGenerator(
        error=GpuProviderBusyError(BUSY_ERROR_MESSAGE)
    )

    client = TestClient(app)
    response = client.post(
        "/api/generate",
        json={"job_id": "job77", "mode": "hf_space", "model_name": "trellis"},
    )
    assert response.status_code == 503
    assert "Mode 2" in response.json()["detail"]
