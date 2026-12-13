import uuid

import pytest

from .util import create_campaign


@pytest.mark.asyncio(loop_scope="session")
async def test_update_campaign_changes_name(fastapi_client):
    created = await create_campaign(fastapi_client)

    response = await fastapi_client.patch(
        f"/api/v1/campaigns/{created['id']}",
        json={"name": "Updated Launch"},
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["name"] == "Updated Launch"
    assert updated["description"] == created["description"]

    stored = await fastapi_client.get(f"/api/v1/campaigns/{created['id']}")
    assert stored.status_code == 200
    assert stored.json() == updated


@pytest.mark.asyncio(loop_scope="session")
async def test_update_campaign_changes_description(fastapi_client):
    created = await create_campaign(fastapi_client)

    response = await fastapi_client.patch(
        f"/api/v1/campaigns/{created['id']}",
        json={"description": "new description"},
    )

    assert response.status_code == 200
    assert response.json()["description"] == "new description"


@pytest.mark.asyncio(loop_scope="session")
async def test_update_campaign_clears_description_with_null(fastapi_client):
    created = await create_campaign(fastapi_client)

    response = await fastapi_client.patch(
        f"/api/v1/campaigns/{created['id']}",
        json={"description": None},
    )

    assert response.status_code == 200
    assert response.json()["description"] is None


@pytest.mark.asyncio(loop_scope="session")
async def test_update_campaign_keeps_fields_when_body_is_empty(fastapi_client):
    created = await create_campaign(fastapi_client)

    response = await fastapi_client.patch(
        f"/api/v1/campaigns/{created['id']}",
        json={},
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["name"] == created["name"]
    assert updated["description"] == created["description"]


@pytest.mark.asyncio(loop_scope="session")
async def test_update_campaign_trims_name_whitespace(fastapi_client):
    created = await create_campaign(fastapi_client)

    response = await fastapi_client.patch(
        f"/api/v1/campaigns/{created['id']}",
        json={"name": "  Updated Launch  "},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Launch"


@pytest.mark.asyncio(loop_scope="session")
async def test_update_campaign_returns_404_when_missing(fastapi_client):
    response = await fastapi_client.patch(
        f"/api/v1/campaigns/{uuid.uuid4()}",
        json={"name": "Updated Launch"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Campaign not found"}


@pytest.mark.asyncio(loop_scope="session")
async def test_update_campaign_rejects_blank_name(fastapi_client):
    created = await create_campaign(fastapi_client)

    response = await fastapi_client.patch(
        f"/api/v1/campaigns/{created['id']}",
        json={"name": "   "},
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_update_campaign_rejects_invalid_id(fastapi_client):
    response = await fastapi_client.patch(
        "/api/v1/campaigns/not-a-uuid",
        json={"name": "Updated Launch"},
    )

    assert response.status_code == 422
