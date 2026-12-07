"""Registration, login and token refresh."""

from typing import Any

from app.helpers.jwt_helper import JWTHelper
from app.helpers.password_helper import hash_password, verify_password
from app.models.user import User
from app.services.base_service import BaseService


class AuthService(BaseService):
    def register(self, email: str, password: str, name: str = "") -> dict[str, Any]:
        email = (email or "").strip().lower()
        if "@" not in email:
            return self.failure("A valid email is required")
        if len(password or "") < 8:
            return self.failure("Password must be at least 8 characters")
        if User.find_by(self.db, email=email):
            return self.failure("Email already registered")
        user = User.create(self.db, email=email, name=name, password_digest=hash_password(password))
        return self.success({"user": user.to_public_dict(), **self._tokens(user)})

    def login(self, email: str, password: str) -> dict[str, Any]:
        user = User.find_by(self.db, email=(email or "").strip().lower())
        if not user or not user.active or not verify_password(password or "", user.password_digest):
            return self.failure("Invalid email or password")
        return self.success({"user": user.to_public_dict(), **self._tokens(user)})

    def refresh(self, refresh_token: str) -> dict[str, Any]:
        try:
            payload = JWTHelper.decode_token(refresh_token or "")
        except ValueError:
            return self.failure("Invalid refresh token")
        if payload.get("type") != "refresh":
            return self.failure("Invalid refresh token")
        user = self.db.get(User, int(payload["sub"]))
        if not user or not user.active:
            return self.failure("Invalid refresh token")
        return self.success(self._tokens(user))

    @staticmethod
    def _tokens(user: User) -> dict[str, str]:
        return {
            "access_token": JWTHelper.create_access_token(user.id, user.email, user.role),
            "refresh_token": JWTHelper.create_refresh_token(user.id),
        }
