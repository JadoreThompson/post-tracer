import uuid

import pytest

from .util import CAMPAIGN_RESPONSE_FIELDS, create_campaign


@pytest.mark.asyncio(loop_scope="session")
async def test_get_campaign_returns_campaign(fastapi_client):
    created = await create_campaign(fastapi_client)

    response = await fastapi_client.get(f"/api/v1/campaigns/{created['id']}")

    assert response.status_code == 200
    campaign = response.json()
    assert campaign == created
    assert set(campaign) == CAMPAIGN_RESPONSE_FIELDS


@pytest.mark.asyncio(loop_scope="session")
async def test_get_campaign_returns_404_when_missing(fastapi_client):
    response = await fastapi_client.get(f"/api/v1/campaigns/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Campaign not found"}


@pytest.mark.asyncio(loop_scope="session")
async def test_get_campaign_rejects_invalid_id(fastapi_client):
    response = await fastapi_client.get("/api/v1/campaigns/not-a-uuid")

    assert response.status_code == 422
