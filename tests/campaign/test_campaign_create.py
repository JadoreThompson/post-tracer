import pytest
from pydantic import ValidationError

from campaign.model import Campaign
from campaign.schema import CampaignResponse
from core.db.session import get_db_session

from .util import make_campaign_create


@pytest.mark.asyncio(loop_scope="session")
async def test_create_persists_campaign_and_returns_it(campaign_service):
    request = make_campaign_create()

    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(request, db_sess)

    assert isinstance(campaign, CampaignResponse)
    assert campaign.name == request.name
    assert campaign.description == request.description

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Campaign, campaign.id)

    assert stored is not None
    assert stored.name == request.name
    assert stored.description == request.description


@pytest.mark.asyncio(loop_scope="session")
async def test_create_allows_missing_description(campaign_service):
    request = make_campaign_create(description=None)

    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(request, db_sess)

    assert campaign.description is None

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Campaign, campaign.id)

    assert stored is not None
    assert stored.description is None


@pytest.mark.asyncio(loop_scope="session")
async def test_create_trims_name_whitespace(campaign_service):
    request = make_campaign_create(name="  Launch  ")

    async with get_db_session() as db_sess:
        campaign = await campaign_service.create(request, db_sess)

    assert campaign.name == "Launch"


@pytest.mark.asyncio(loop_scope="session")
async def test_create_allows_duplicate_names(campaign_service):
    first = make_campaign_create(name="Launch")
    second = make_campaign_create(name="Launch")

    async with get_db_session() as db_sess:
        first_campaign = await campaign_service.create(first, db_sess)
        second_campaign = await campaign_service.create(second, db_sess)

    assert first_campaign.id != second_campaign.id
    assert first_campaign.name == second_campaign.name == "Launch"


def test_create_raises_validation_error_when_name_is_blank():
    with pytest.raises(ValidationError):
        make_campaign_create(name="   ")


def test_create_raises_validation_error_when_name_is_empty():
    with pytest.raises(ValidationError):
        make_campaign_create(name="")
