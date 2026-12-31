import pytest

from campaign.schema import CampaignUpdate
from core.db.session import get_db_session

from .util import create_campaign, make_campaign_create


@pytest.mark.asyncio(loop_scope="session")
async def test_create_enables_analytics_by_default(campaign_service):
    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(make_campaign_create(), db_sess)

    assert campaign.analytics_enabled is True


@pytest.mark.asyncio(loop_scope="session")
async def test_create_can_disable_analytics(campaign_service):
    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(
            make_campaign_create(analytics_enabled=False), db_sess
        )

    assert campaign.analytics_enabled is False


@pytest.mark.asyncio(loop_scope="session")
async def test_update_toggles_analytics(campaign_service):
    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(make_campaign_create(), db_sess)

    async with get_db_session() as db_sess:
        disabled = await campaign_service.update(
            campaign.id, CampaignUpdate(analytics_enabled=False), db_sess
        )
    assert disabled.analytics_enabled is False
    assert disabled.name == campaign.name

    async with get_db_session() as db_sess:
        kept = await campaign_service.update(campaign.id, CampaignUpdate(), db_sess)
    assert kept.analytics_enabled is False

    async with get_db_session() as db_sess:
        enabled = await campaign_service.update(
            campaign.id, CampaignUpdate(analytics_enabled=True), db_sess
        )
    assert enabled.analytics_enabled is True


@pytest.mark.asyncio(loop_scope="session")
async def test_list_analytics_enabled_ids_excludes_disabled(campaign_service):
    async with get_db_session() as db_sess:
        enabled = await campaign_service.create(make_campaign_create(), db_sess)
        disabled = await campaign_service.create(
            make_campaign_create(analytics_enabled=False), db_sess
        )

    async with get_db_session() as db_sess:
        ids = await campaign_service.list_analytics_enabled_ids(db_sess)

    assert enabled.id in ids
    assert disabled.id not in ids


@pytest.mark.asyncio(loop_scope="session")
async def test_router_create_defaults_analytics_enabled(fastapi_client):
    created = await create_campaign(fastapi_client)

    assert created["analytics_enabled"] is True


@pytest.mark.asyncio(loop_scope="session")
async def test_router_patch_toggles_analytics(fastapi_client):
    created = await create_campaign(fastapi_client)

    response = await fastapi_client.patch(
        f"/api/v1/campaigns/{created['id']}",
        json={"analytics_enabled": False},
    )
    assert response.status_code == 200
    assert response.json()["analytics_enabled"] is False

    stored = await fastapi_client.get(f"/api/v1/campaigns/{created['id']}")
    assert stored.json()["analytics_enabled"] is False

    response = await fastapi_client.patch(
        f"/api/v1/campaigns/{created['id']}",
        json={"analytics_enabled": True},
    )
    assert response.json()["analytics_enabled"] is True


@pytest.mark.asyncio(loop_scope="session")
async def test_router_patch_rejects_invalid_analytics_enabled(fastapi_client):
    created = await create_campaign(fastapi_client)

    response = await fastapi_client.patch(
        f"/api/v1/campaigns/{created['id']}",
        json={"analytics_enabled": "maybe"},
    )

    assert response.status_code == 422
