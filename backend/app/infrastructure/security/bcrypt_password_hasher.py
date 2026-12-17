"""Bcrypt implementation of the PasswordHasher outbound port."""

import bcrypt

from app.domain.ports.outbound.password_hasher import PasswordHasher


class BcryptPasswordHasher(PasswordHasher):
    """Hashes and verifies passwords directly with bcrypt."""

    def hash(self, plain_password: str) -> str:
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
        return hashed.decode("utf-8")

    def verify(self, plain_password: str, hashed_password: str) -> bool:
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                hashed_password.encode("utf-8"),
            )
        except (ValueError, TypeError):
            return False
