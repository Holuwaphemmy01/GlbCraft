"""Integration tests for POST /api/generate (Colab T4 & Hugging Face Space modes)."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.adapters.outbound.ai_providers.colab_mesh_generator import (
    COLAB_UNREACHABLE_MESSAGE,
    ColabMeshGenerator,
)
from app.adapters.outbound.ai_providers.hf_space_mesh_generator import BUSY_ERROR_MESSAGE
from app.adapters.outbound.storage.local_file_storage import LocalFileStorage
from app.domain.exceptions import GpuProviderBusyError
from app.domain.models.user import User
from app.domain.ports.outbound.mesh_generator import MeshGenerator
from app.infrastructure.dependencies import (
    get_colab_mesh_generator,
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
        validate_colab_url: bool = False,
    ) -> None:
        self._mesh_bytes = mesh_bytes
        self._ext = ext
        self._error = error
        self._validate_colab_url = validate_colab_url

    def generate(
        self,
        image_path: Path,
        model_name: str,
        hf_token: str | None = None,
        custom_url: str | None = None,
        mc_resolution: int = 256,
        foreground_ratio: float = 0.85,
    ) -> tuple[bytes, str]:
        if self._validate_colab_url:
            ColabMeshGenerator.validate_and_normalize_url(custom_url)
        if self._error is not None:
            raise self._error
        return self._mesh_bytes, self._ext


def test_generate_requires_authentication() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/generate",
        json={"job_id": "abc123", "mode": "colab", "custom_url": "https://x.gradio.live"},
    )
    assert response.status_code == 401


def test_generate_colab_valid_url_saves_and_serves_glb(tmp_path: Path) -> None:
    app = create_app()
    fake_user = User(id="user-1", email="artist@glbcraft.dev", password_hash="hashed")
    storage = LocalFileStorage(tmp_path)
    storage.save_bytes("cutouts", "job42_cutout.png", b"fake-cutout-png")

    mock_payload = b"glTF\x02\x00\x00\x00colab-glb-data"
    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_file_storage] = lambda: storage
    app.dependency_overrides[get_colab_mesh_generator] = lambda: MockMeshGenerator(
        mesh_bytes=mock_payload, ext="glb", validate_colab_url=True
    )

    client = TestClient(app)
    response = client.post(
        "/api/generate",
        json={
            "job_id": "job42",
            "mode": "colab",
            "custom_url": "https://test123.gradio.live",
            "mc_resolution": 256,
            "foreground_ratio": 0.85,
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data == {
        "job_id": "job42",
        "mode": "colab",
        "model_name": "triposr",
        "raw_mesh_url": "/api/files/raw_meshes/job42_raw.glb",
        "raw_mesh_format": "glb",
        "file_size_bytes": len(mock_payload),
    }

    mesh_resp = client.get(data["raw_mesh_url"])
    assert mesh_resp.status_code == 200
    assert mesh_resp.headers["content-type"].startswith("model/gltf-binary")
    assert mesh_resp.content == mock_payload


def test_generate_colab_missing_or_invalid_url_returns_400(tmp_path: Path) -> None:
    app = create_app()
    fake_user = User(id="user-1", email="artist@glbcraft.dev", password_hash="hashed")
    storage = LocalFileStorage(tmp_path)
    storage.save_bytes("cutouts", "job43_cutout.png", b"fake-cutout-png")

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_file_storage] = lambda: storage
    app.dependency_overrides[get_colab_mesh_generator] = lambda: MockMeshGenerator(
        validate_colab_url=True
    )

    client = TestClient(app)
    missing_resp = client.post(
        "/api/generate",
        json={"job_id": "job43", "mode": "colab"},
    )
    assert missing_resp.status_code == 400

    invalid_resp = client.post(
        "/api/generate",
        json={"job_id": "job43", "mode": "colab", "custom_url": "not-a-valid-url"},
    )
    assert invalid_resp.status_code == 400


def test_generate_colab_unreachable_returns_503(tmp_path: Path) -> None:
    app = create_app()
    fake_user = User(id="user-1", email="artist@glbcraft.dev", password_hash="hashed")
    storage = LocalFileStorage(tmp_path)
    storage.save_bytes("cutouts", "job44_cutout.png", b"fake-cutout-png")

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_file_storage] = lambda: storage
    app.dependency_overrides[get_colab_mesh_generator] = lambda: MockMeshGenerator(
        error=GpuProviderBusyError(COLAB_UNREACHABLE_MESSAGE),
        validate_colab_url=True,
    )

    client = TestClient(app)
    response = client.post(
        "/api/generate",
        json={
            "job_id": "job44",
            "mode": "colab",
            "custom_url": "https://expired.gradio.live",
        },
    )
    assert response.status_code == 503
    assert "Colab GPU worker" in response.json()["detail"]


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


def test_generate_hf_space_returns_503_with_mode_2_hint_when_busy(tmp_path: Path) -> None:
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
