"""Unit tests for the pure User domain entity and Hexagonal Architecture boundaries."""

import ast
from datetime import timezone
from pathlib import Path

from app.domain.models.user import User

DOMAIN_DIR = Path(__file__).resolve().parents[2] / "app" / "domain"
FORBIDDEN_IMPORTS = {
    "pymongo",
    "bson",
    "motor",
    "fastapi",
    "starlette",
    "sqlalchemy",
    "pydantic",
    "pydantic_settings",
}


def test_user_entity_defaults() -> None:
    user = User(email="artist@glbcraft.dev", password_hash="hashed-secret")

    assert user.id is None
    assert user.email == "artist@glbcraft.dev"
    assert user.password_hash == "hashed-secret"
    assert user.plan_tier == "free"
    assert user.credits == 5
    assert user.created_at.tzinfo == timezone.utc


def test_domain_layer_has_zero_framework_or_db_imports() -> None:
    python_files = list(DOMAIN_DIR.rglob("*.py"))
    assert python_files, "Expected domain Python modules to exist."

    violations: list[str] = []
    for file_path in python_files:
        tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root_pkg = alias.name.split(".")[0]
                    if root_pkg in FORBIDDEN_IMPORTS:
                        violations.append(f"{file_path.name}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                root_pkg = node.module.split(".")[0]
                if root_pkg in FORBIDDEN_IMPORTS:
                    violations.append(f"{file_path.name}: from {node.module} import ...")

    assert not violations, f"Forbidden imports in domain layer: {violations}"
