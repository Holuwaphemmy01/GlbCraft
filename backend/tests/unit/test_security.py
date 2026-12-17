"""Unit tests for bcrypt password hashing, JWT token provider, and port purity."""

import ast
from datetime import timedelta
from pathlib import Path
import sys

import pytest

from app.domain.exceptions import InvalidTokenError, TokenExpiredError
from app.infrastructure.security.bcrypt_password_hasher import BcryptPasswordHasher
from app.infrastructure.security.jwt_token_provider import JwtTokenProvider

OUTBOUND_PORTS_DIR = (
    Path(__file__).resolve().parents[2] / "app" / "domain" / "ports" / "outbound"
)


def test_bcrypt_hash_and_verify() -> None:
    hasher = BcryptPasswordHasher()
    plain = "S3cure!GLBcraft#2026"

    hash_one = hasher.hash(plain)
    hash_two = hasher.hash(plain)

    assert hash_one != plain
    assert hash_one.startswith("$2")
    assert hash_one != hash_two  # distinct random salts

    assert hasher.verify(plain, hash_one) is True
    assert hasher.verify(plain, hash_two) is True
    assert hasher.verify("wrong-password", hash_one) is False
    assert hasher.verify(plain, "not-a-valid-bcrypt-hash") is False


def test_jwt_create_and_verify_valid_token() -> None:
    provider = JwtTokenProvider(
        secret_key="unit-test-secret-key-at-least-32-bytes-long",
        algorithm="HS256",
        default_expire_minutes=60,
    )

    token = provider.create_access_token(
        subject="user-123",
        extra_claims={"plan_tier": "free", "credits": 5},
    )
    payload = provider.verify_access_token(token)

    assert payload["sub"] == "user-123"
    assert payload["plan_tier"] == "free"
    assert payload["credits"] == 5
    assert "iat" in payload
    assert "exp" in payload


def test_jwt_verify_expired_token_raises_token_expired_error() -> None:
    provider = JwtTokenProvider(
        secret_key="unit-test-secret-key-at-least-32-bytes-long",
        algorithm="HS256",
    )

    expired_token = provider.create_access_token(
        subject="user-123",
        expires_delta=timedelta(seconds=-5),
    )

    with pytest.raises(TokenExpiredError):
        provider.verify_access_token(expired_token)


def test_jwt_verify_tampered_or_malformed_token_raises_invalid_token_error() -> None:
    provider = JwtTokenProvider(
        secret_key="unit-test-secret-key-at-least-32-bytes-long",
        algorithm="HS256",
    )
    other_provider = JwtTokenProvider(
        secret_key="different-secret-key-at-least-32-bytes-long",
        algorithm="HS256",
    )

    valid_token = provider.create_access_token(subject="user-123")
    tampered_token = valid_token[:-4] + ("AAAA" if not valid_token.endswith("AAAA") else "BBBB")
    wrong_secret_token = other_provider.create_access_token(subject="user-123")

    with pytest.raises(InvalidTokenError):
        provider.verify_access_token(tampered_token)

    with pytest.raises(InvalidTokenError):
        provider.verify_access_token(wrong_secret_token)

    with pytest.raises(InvalidTokenError):
        provider.verify_access_token("not.a.jwt")


def test_security_ports_have_zero_third_party_imports() -> None:
    stdlib_modules = sys.stdlib_module_names
    port_files = [
        OUTBOUND_PORTS_DIR / "password_hasher.py",
        OUTBOUND_PORTS_DIR / "token_provider.py",
    ]

    for file_path in port_files:
        tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root_pkg = alias.name.split(".")[0]
                    assert root_pkg in stdlib_modules or root_pkg == "app", (
                        f"Unexpected third-party import '{alias.name}' in {file_path.name}"
                    )
            elif isinstance(node, ast.ImportFrom) and node.module:
                root_pkg = node.module.split(".")[0]
                assert root_pkg in stdlib_modules or root_pkg == "app", (
                    f"Unexpected third-party import '{node.module}' in {file_path.name}"
                )
