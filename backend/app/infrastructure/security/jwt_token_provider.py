"""PyJWT implementation of the TokenProvider outbound port."""

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from app.domain.exceptions import InvalidTokenError, TokenExpiredError
from app.domain.ports.outbound.token_provider import TokenProvider
from app.infrastructure.config import get_settings


class JwtTokenProvider(TokenProvider):
    """Issues and verifies signed JWT access tokens using PyJWT."""

    def __init__(
        self,
        secret_key: str | None = None,
        algorithm: str | None = None,
        default_expire_minutes: int | None = None,
    ) -> None:
        settings = get_settings()
        self._secret_key = secret_key if secret_key is not None else settings.jwt_secret_key
        self._algorithm = algorithm if algorithm is not None else settings.jwt_algorithm
        self._default_expire_minutes = (
            default_expire_minutes
            if default_expire_minutes is not None
            else settings.jwt_access_token_expire_minutes
        )

    def create_access_token(
        self,
        subject: str,
        extra_claims: dict[str, Any] | None = None,
        expires_delta: timedelta | None = None,
    ) -> str:
        now = datetime.now(timezone.utc)
        delta = (
            expires_delta
            if expires_delta is not None
            else timedelta(minutes=self._default_expire_minutes)
        )
        expire = now + delta

        payload: dict[str, Any] = dict(extra_claims) if extra_claims else {}
        payload.update(
            {
                "sub": subject,
                "iat": now,
                "exp": expire,
            }
        )

        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def verify_access_token(self, token: str) -> dict[str, Any]:
        try:
            decoded: dict[str, Any] = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._algorithm],
            )
            return decoded
        except jwt.ExpiredSignatureError as exc:
            raise TokenExpiredError("Access token has expired.") from exc
        except jwt.InvalidTokenError as exc:
            raise InvalidTokenError("Invalid access token.") from exc
