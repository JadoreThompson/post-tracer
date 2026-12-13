import pytest

from .util import CAMPAIGN_RESPONSE_FIELDS, make_campaign_payload


@pytest.mark.asyncio(loop_scope="session")
async def test_create_campaign_returns_created_campaign(fastapi_client):
    payload = make_campaign_payload()

    response = await fastapi_client.post("/api/v1/campaigns/", json=payload)

    assert response.status_code == 201
    campaign = response.json()
    assert set(campaign) == CAMPAIGN_RESPONSE_FIELDS
    assert campaign["name"] == payload["name"]
    assert campaign["description"] == payload["description"]

    stored = await fastapi_client.get(f"/api/v1/campaigns/{campaign['id']}")
    assert stored.status_code == 200
    assert stored.json() == campaign


@pytest.mark.asyncio(loop_scope="session")
async def test_create_campaign_allows_missing_description(fastapi_client):
    response = await fastapi_client.post(
        "/api/v1/campaigns/", json={"name": "Launch"}
    )

    assert response.status_code == 201
    assert response.json()["description"] is None


@pytest.mark.asyncio(loop_scope="session")
async def test_create_campaign_trims_name_whitespace(fastapi_client):
    response = await fastapi_client.post(
        "/api/v1/campaigns/", json={"name": "  Launch  "}
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Launch"


@pytest.mark.asyncio(loop_scope="session")
async def test_create_campaign_rejects_blank_name(fastapi_client):
    response = await fastapi_client.post(
        "/api/v1/campaigns/", json={"name": "   "}
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_create_campaign_rejects_empty_name(fastapi_client):
    response = await fastapi_client.post(
        "/api/v1/campaigns/", json={"name": ""}
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_create_campaign_rejects_missing_name(fastapi_client):
    response = await fastapi_client.post("/api/v1/campaigns/", json={})

    assert response.status_code == 422
