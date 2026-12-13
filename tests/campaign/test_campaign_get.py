import uuid

import pytest

from campaign.exc import CampaignNotFoundException
from core.db.session import get_db_session

from .util import make_campaign_create


@pytest.mark.asyncio(loop_scope="session")
async def test_get_returns_campaign(campaign_service):
    request = make_campaign_create()

    async with get_db_session() as db_sess:
        created = await campaign_service.create(request, db_sess)

    async with get_db_session() as db_sess:
        campaign = await campaign_service.get(created.id, db_sess)

    assert campaign.id == created.id
    assert campaign.name == request.name
    assert campaign.description == request.description


@pytest.mark.asyncio(loop_scope="session")
async def test_get_returns_correct_campaign_among_many(campaign_service):
    first = make_campaign_create()
    second = make_campaign_create()

    async with get_db_session() as db_sess:
        first_campaign = await campaign_service.create(first, db_sess)
        second_campaign = await campaign_service.create(second, db_sess)

    async with get_db_session() as db_sess:
        campaign = await campaign_service.get(second_campaign.id, db_sess)

    assert campaign.id == second_campaign.id
    assert campaign.id != first_campaign.id
    assert campaign.name == second.name


@pytest.mark.asyncio(loop_scope="session")
async def test_get_raises_when_campaign_missing(campaign_service):
    with pytest.raises(CampaignNotFoundException):
        async with get_db_session() as db_sess:
            await campaign_service.get(uuid.uuid4(), db_sess)
