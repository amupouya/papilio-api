import httpx
import pytest

from papilio_api.fastapi import BaseIn, Controller, FastAPI, delete, patch, put
from papilio_api.val import pydantic as val


class SettingsIn(BaseIn):
    bio: str | None
    notifications: bool


class SettingsPatch(BaseIn):
    bio: str | None = None
    notifications: bool = True


class Settings(Controller):
    path = "/settings"

    @put("/{settings_id}")
    async def replace(self, settings_id: val.PositiveInt, data: SettingsIn) -> SettingsIn:
        return data

    @patch("/{settings_id}")
    async def update(self, settings_id: val.PositiveInt, data: SettingsPatch) -> dict[str, object]:
        return data.model_dump(exclude_unset=True)

    @delete("/{settings_id}", status_code=204)
    async def remove(self, settings_id: val.PositiveInt) -> None:
        pass


@pytest.mark.anyio
async def test_write_decorators_preserve_native_request_and_response_semantics() -> None:
    app = FastAPI(controllers=[Settings])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        data = {"bio": None, "notifications": False}
        replaced = await client.put("/settings/1", json=data)
        missing = await client.put("/settings/1", json={"notifications": True})
        unchanged = await client.patch("/settings/1", json={})
        changed = await client.patch("/settings/1", json=data)
        removed = await client.delete("/settings/1")

    assert (replaced.status_code, replaced.json()) == (200, data)
    assert missing.status_code == 422
    assert (unchanged.status_code, unchanged.json()) == (200, {})
    assert (changed.status_code, changed.json()) == (200, data)
    assert (removed.status_code, removed.content) == (204, b"")
    assert set(app.openapi()["paths"]["/settings/{settings_id}"]) == {"put", "patch", "delete"}
