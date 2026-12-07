from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated, assert_type

import httpx
import pytest

from papilio_api.fastapi import Controller, Depends, FastAPI, get
from papilio_api.fastapi.inputs import Header
from papilio_api.fastapi.security import APIKeyHeader, authenticate


@dataclass(frozen=True)
class Account:
    id: str


@pytest.mark.anyio
async def test_authenticate_requires_bearer_and_reuses_the_identity_in_one_request() -> None:
    verified: list[str] = []

    async def verify(token: str) -> Account | None:
        verified.append(token)
        return Account(id="alice") if token == "demo-token" else None

    current_account = authenticate(verify)
    assert_type(current_account, Callable[..., Awaitable[Account]])

    class Accounts(Controller):
        @get("/me", dependencies=[Depends(current_account)])
        async def me(self, account: Annotated[Account, Depends(current_account)]) -> Account:
            return account

    app = FastAPI(controllers=[Accounts])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        missing = await client.get("/me")
        wrong_scheme = await client.get("/me", headers={"Authorization": "Basic demo-token"})
        invalid = await client.get("/me", headers={"Authorization": "Bearer reject-me"})
        accepted = await client.get("/me", headers={"Authorization": "Bearer demo-token"})

    assert missing.status_code == wrong_scheme.status_code == invalid.status_code == 401
    assert invalid.headers["WWW-Authenticate"] == "Bearer"
    assert "reject-me" not in invalid.text
    assert (accepted.status_code, accepted.json()) == (200, {"id": "alice"})
    assert verified == ["reject-me", "demo-token"]
    schema = app.openapi()
    operation = schema["paths"]["/me"]["get"]
    assert operation["security"] == [{"HTTPBearer": []}]


@dataclass(frozen=True)
class ClientCredentials:
    account_id: str
    key: str


async def _verify_key(key: str) -> Account | None:
    return Account(id="reports") if key == "demo-key" else None


async def _read_credentials(
    x_account: Annotated[str, Header()],
    x_service_key: Annotated[str | None, Header()] = None,
) -> ClientCredentials | None:
    if x_service_key is None:
        return None
    return ClientCredentials(account_id=x_account, key=x_service_key)


async def _verify_client(credentials: ClientCredentials) -> Account | None:
    if credentials.key == "demo-key" and credentials.account_id == "reports":
        return Account(id=credentials.account_id)
    return None


@pytest.mark.anyio
async def test_authenticate_composes_native_schemes_and_typed_custom_credentials() -> None:
    api_key = APIKeyHeader(name="X-Service-Key", scheme_name="ServiceKey", auto_error=False)
    service = authenticate(_verify_key, credential=api_key, challenge="APIKey")
    client_identity = authenticate(
        _verify_client,
        credential=_read_credentials,
        challenge='APIKey realm="reports"',
    )

    app = FastAPI()

    async def service_info(account: Annotated[Account, Depends(service)]) -> Account:
        return account

    app.add_api_route("/service", service_info, methods=["GET"])

    async def client_info(account: Annotated[Account, Depends(client_identity)]) -> Account:
        return account

    app.add_api_route("/client", client_info, methods=["GET"])

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        service_ok = await client.get("/service", headers={"X-Service-Key": "demo-key"})
        service_missing = await client.get("/service")
        client_ok = await client.get(
            "/client", headers={"X-Account": "reports", "X-Service-Key": "demo-key"}
        )
        client_rejected = await client.get(
            "/client", headers={"X-Account": "other", "X-Service-Key": "demo-key"}
        )

    assert (service_ok.status_code, client_ok.status_code) == (200, 200)
    assert service_missing.status_code == client_rejected.status_code == 401
    assert service_missing.headers["WWW-Authenticate"] == "APIKey"
    assert client_rejected.headers["WWW-Authenticate"] == 'APIKey realm="reports"'
    scheme = app.openapi()["components"]["securitySchemes"]["ServiceKey"]
    assert scheme == {"type": "apiKey", "in": "header", "name": "X-Service-Key"}
