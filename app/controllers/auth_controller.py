"""Auth endpoints: register, login, refresh, me."""

from fastapi.responses import JSONResponse

from app.controllers.base_controller import BaseController, before_action
from app.controllers.concerns.authenticatable import Authenticatable
from app.jobs.welcome_email_job import send_welcome_email
from app.helpers.task_dispatch import dispatch_celery_task
from app.models.user import User
from app.services.auth_service import AuthService


class AuthController(Authenticatable, BaseController):
    @before_action(only=["me"])
    def _require_login(self) -> None:
        self.authenticate_user()

    async def register(self) -> JSONResponse:
        body = await self._get_body_json()
        result = AuthService(self.db).register(body.get("email", ""), body.get("password", ""), body.get("name", ""))
        if not result["ok"]:
            return self.render_error(result["error"], 422)
        user = result["data"]["user"]
        dispatch_celery_task(send_welcome_email, queue="mailers", user_id=user["id"])
        return self.render_json(result["data"], status=201)

    async def login(self) -> JSONResponse:
        body = await self._get_body_json()
        result = AuthService(self.db).login(body.get("email", ""), body.get("password", ""))
        if not result["ok"]:
            return self.render_error(result["error"], 401)
        return self.render_json(result["data"])

    async def refresh(self) -> JSONResponse:
        body = await self._get_body_json()
        result = AuthService(self.db).refresh(body.get("refresh_token", ""))
        if not result["ok"]:
            return self.render_error(result["error"], 401)
        return self.render_json(result["data"])

    def me(self) -> JSONResponse:
        user = self.db.get(User, self._user_id())
        if not user:
            return self.render_error("User not found", 404)
        return self.render_json(user.to_public_dict())
