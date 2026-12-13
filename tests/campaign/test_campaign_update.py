import uuid

import pytest
from pydantic import ValidationError

from campaign.exc import CampaignNotFoundException
from campaign.model import Campaign
from campaign.schema import CampaignUpdate
from core.db.session import get_db_session

from .util import make_campaign_create


@pytest.mark.asyncio(loop_scope="session")
async def test_update_changes_name(campaign_service):
    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(make_campaign_create(), db_sess)

    new_name = f"updated-{uuid.uuid4().hex}"
    async with get_db_session() as db_sess:
        result = await campaign_service.update(
            campaign.id, CampaignUpdate(name=new_name), db_sess
        )

    assert result.id == campaign.id
    assert result.name == new_name

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Campaign, campaign.id)

    assert stored.name == new_name


@pytest.mark.asyncio(loop_scope="session")
async def test_update_changes_description(campaign_service):
    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(make_campaign_create(), db_sess)

    async with get_db_session() as db_sess:
        result = await campaign_service.update(
            campaign.id,
            CampaignUpdate(description="new description"),
            db_sess,
        )

    assert result.description == "new description"


@pytest.mark.asyncio(loop_scope="session")
async def test_update_clears_description_when_null(campaign_service):
    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(make_campaign_create(), db_sess)

    async with get_db_session() as db_sess:
        result = await campaign_service.update(
            campaign.id,
            CampaignUpdate(description=None),
            db_sess,
        )

    assert result.description is None

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Campaign, campaign.id)

    assert stored.description is None


@pytest.mark.asyncio(loop_scope="session")
async def test_update_keeps_fields_that_are_not_provided(campaign_service):
    request = make_campaign_create()

    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(request, db_sess)

    async with get_db_session() as db_sess:
        result = await campaign_service.update(
            campaign.id,
            CampaignUpdate(),
            db_sess,
        )

    assert result.name == request.name
    assert result.description == request.description


@pytest.mark.asyncio(loop_scope="session")
async def test_update_only_changes_provided_field(campaign_service):
    request = make_campaign_create()

    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(request, db_sess)

    new_name = f"updated-{uuid.uuid4().hex}"
    async with get_db_session() as db_sess:
        result = await campaign_service.update(
            campaign.id,
            CampaignUpdate(name=new_name),
            db_sess,
        )

    assert result.name == new_name
    assert result.description == request.description


@pytest.mark.asyncio(loop_scope="session")
async def test_update_trims_name_whitespace(campaign_service):
    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(make_campaign_create(), db_sess)

    async with get_db_session() as db_sess:
        result = await campaign_service.update(
            campaign.id,
            CampaignUpdate(name="  Updated Launch  "),
            db_sess,
        )

    assert result.name == "Updated Launch"


@pytest.mark.asyncio(loop_scope="session")
async def test_update_raises_when_campaign_missing(campaign_service):
    with pytest.raises(CampaignNotFoundException):
        async with get_db_session() as db_sess:
            await campaign_service.update(
                uuid.uuid4(),
                CampaignUpdate(name="Updated Launch"),
                db_sess,
            )


def test_update_raises_validation_error_when_name_is_blank():
    with pytest.raises(ValidationError):
        CampaignUpdate(name="   ")
