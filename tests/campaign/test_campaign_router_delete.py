import uuid

import pytest

from .util import create_campaign


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_campaign_removes_campaign(fastapi_client):
    created = await create_campaign(fastapi_client)

    response = await fastapi_client.delete(f"/api/v1/campaigns/{created['id']}")

    assert response.status_code == 204
    assert response.content == b""

    stored = await fastapi_client.get(f"/api/v1/campaigns/{created['id']}")
    assert stored.status_code == 404


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_campaign_removes_only_target(fastapi_client):
    target = await create_campaign(fastapi_client)
    other = await create_campaign(fastapi_client)

    response = await fastapi_client.delete(f"/api/v1/campaigns/{target['id']}")

    assert response.status_code == 204

    deleted = await fastapi_client.get(f"/api/v1/campaigns/{target['id']}")
    remaining = await fastapi_client.get(f"/api/v1/campaigns/{other['id']}")

    assert deleted.status_code == 404
    assert remaining.status_code == 200
    assert remaining.json() == other


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_campaign_returns_404_when_missing(fastapi_client):
    response = await fastapi_client.delete(f"/api/v1/campaigns/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Campaign not found"}


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_campaign_rejects_invalid_id(fastapi_client):
    response = await fastapi_client.delete("/api/v1/campaigns/not-a-uuid")

    assert response.status_code == 422
