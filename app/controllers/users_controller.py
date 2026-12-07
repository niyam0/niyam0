"""Users CRUD (admin for list/destroy; owner or admin for show/update)."""

from sqlalchemy import select

from app.controllers.base_controller import BaseController, before_action
from app.controllers.concerns.authenticatable import Authenticatable
from app.controllers.concerns.paginatable import Paginatable
from app.models.user import User


class UsersController(Authenticatable, Paginatable, BaseController):
    @before_action
    def _login(self) -> None:
        self.authenticate_user()

    @before_action(only=["index", "destroy"])
    def _admin(self) -> None:
        self.require_admin()

    def index(self):
        page = int(self.params.get("page", 1))
        per_page = int(self.params["per_page"]) if "per_page" in self.params else None
        result = self.paginate(select(User).order_by(User.id), page=page, per_page=per_page)
        return self.render_json([u.to_public_dict() for u in result["data"]], meta=result["meta"].model_dump())

    def show(self):
        user = User.find(self.db, int(self.params["id"]))
        self.require_owner(user)
        return self.render_json(user.to_public_dict())

    async def update(self):
        user = User.find(self.db, int(self.params["id"]))
        self.require_owner(user)
        body = await self._get_body_json()
        attrs = {k: body[k] for k in ("name",) if k in body}
        if self._role() == "admin":
            attrs.update({k: body[k] for k in ("role", "active") if k in body})
        user.update(self.db, **attrs)
        return self.render_json(user.to_public_dict())

    def destroy(self):
        User.find(self.db, int(self.params["id"])).destroy(self.db)
        return self.render_json({"deleted": True})
