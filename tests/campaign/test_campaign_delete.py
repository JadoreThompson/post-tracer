import uuid

import pytest

from campaign.exc import CampaignNotFoundException
from campaign.model import Campaign
from core.db.session import get_db_session

from .util import make_campaign_create


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_removes_campaign(campaign_service):
    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(make_campaign_create(), db_sess)

    async with get_db_session() as db_sess:
        await campaign_service.delete(campaign.id, db_sess)

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Campaign, campaign.id)

    assert stored is None


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_removes_only_target_campaign(campaign_service):
    async with get_db_session() as db_sess:
        target = await campaign_service.create(make_campaign_create(), db_sess)
        other = await campaign_service.create(make_campaign_create(), db_sess)

    async with get_db_session() as db_sess:
        await campaign_service.delete(target.id, db_sess)

    async with get_db_session() as db_sess:
        deleted = await db_sess.get(Campaign, target.id)
        remaining = await db_sess.get(Campaign, other.id)

    assert deleted is None
    assert remaining is not None
    assert remaining.name == other.name


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_raises_when_campaign_missing(campaign_service):
    with pytest.raises(CampaignNotFoundException):
        async with get_db_session() as db_sess:
            await campaign_service.delete(uuid.uuid4(), db_sess)
