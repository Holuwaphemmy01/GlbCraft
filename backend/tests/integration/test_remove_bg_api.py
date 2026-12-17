"""Integration tests for POST /api/remove-bg and GET /api/files/{subfolder}/{filename}."""

import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.adapters.outbound.storage.local_file_storage import LocalFileStorage
from app.domain.models.user import User
from app.infrastructure.dependencies import get_current_user, get_file_storage
from app.main import create_app


def _make_synthetic_jpeg(width: int = 2000, height: int = 1500) -> bytes:
    """Create a synthetic high-res RGB JPEG with a colored object on a white background."""
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle(
        [width // 4, height // 4, (width * 3) // 4, (height * 3) // 4],
        fill=(40, 110, 220),
    )
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    img.close()
    return buf.getvalue()


def test_remove_bg_requires_authentication() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/remove-bg",
        files={"file": ("sample.jpg", _make_synthetic_jpeg(400, 300), "image/jpeg")},
    )
    assert response.status_code == 401


def test_remove_bg_resizes_produces_rgba_cutout_and_serves_file(tmp_path: Path) -> None:
    app = create_app()
    fake_user = User(id="user-1", email="artist@glbcraft.dev", password_hash="hashed")
    storage = LocalFileStorage(tmp_path)

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_file_storage] = lambda: storage

    client = TestClient(app)
    jpeg_bytes = _make_synthetic_jpeg(2000, 1500)

    response = client.post(
        "/api/remove-bg",
        files={"file": ("product.jpg", jpeg_bytes, "image/jpeg")},
        data={"remove_bg": "true"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["original_filename"] == "product.jpg"
    assert payload["bg_removed"] is True
    assert payload["width"] <= 1024
    assert payload["height"] <= 1024
    assert payload["width"] == 1024
    assert payload["height"] == 768
    assert payload["original_url"].startswith("/api/files/uploads/")
    assert payload["cutout_url"].startswith("/api/files/cutouts/")

    cutout_resp = client.get(payload["cutout_url"])
    assert cutout_resp.status_code == 200
    assert cutout_resp.headers["content-type"].startswith("image/png")

    with Image.open(io.BytesIO(cutout_resp.content)) as cutout_img:
        assert cutout_img.mode == "RGBA"
        assert cutout_img.size == (1024, 768)

    orig_resp = client.get(payload["original_url"])
    assert orig_resp.status_code == 200
    assert orig_resp.headers["content-type"].startswith("image/png")
