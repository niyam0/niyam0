"""Password hashing (PBKDF2-SHA256 via passlib; no native bcrypt dependency)."""

from passlib.context import CryptContext

_ctx = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def hash_password(password: str) -> str:
    return _ctx.hash(password)


def verify_password(password: str, digest: str) -> bool:
    try:
        return _ctx.verify(password, digest)
    except Exception:
        return False
