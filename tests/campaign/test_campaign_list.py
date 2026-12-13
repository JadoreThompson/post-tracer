import asyncio

import pytest

from campaign.enums import CampaignSortField, SortOrder
from campaign.schema import CampaignUpdate
from core.db.session import get_db_session

from .util import make_campaign_create


async def _seed(campaign_service, count: int, **overrides):
    campaigns = []
    async with get_db_session() as db_sess:
        for index in range(count):
            request = make_campaign_create(name=f"campaign-{index}", **overrides)
            campaigns.append(await campaign_service.create(request, db_sess))
            await asyncio.sleep(0.001)
    return campaigns


@pytest.mark.asyncio(loop_scope="session")
async def test_list_returns_page_and_signals_next_page(campaign_service):
    campaigns = await _seed(campaign_service, 3)

    async with get_db_session() as db_sess:
        page, has_next = await campaign_service.list(db_sess, page=1, limit=2)

    assert len(page) == 2
    assert {campaign.id for campaign in page} <= {c.id for c in campaigns}
    assert has_next is True


@pytest.mark.asyncio(loop_scope="session")
async def test_list_returns_second_page_without_overlap(campaign_service):
    campaigns = await _seed(campaign_service, 3)
    expected_ids = {campaign.id for campaign in campaigns}

    async with get_db_session() as db_sess:
        first, _ = await campaign_service.list(db_sess, page=1, limit=2)

    async with get_db_session() as db_sess:
        second, has_next = await campaign_service.list(db_sess, page=2, limit=2)

    first_ids = {campaign.id for campaign in first}
    second_ids = {campaign.id for campaign in second}

    assert first_ids | second_ids == expected_ids
    assert first_ids.isdisjoint(second_ids)
    assert has_next is False


@pytest.mark.asyncio(loop_scope="session")
async def test_list_returns_everything_when_under_limit(campaign_service):
    campaigns = await _seed(campaign_service, 2)
    expected_ids = {campaign.id for campaign in campaigns}

    async with get_db_session() as db_sess:
        page, has_next = await campaign_service.list(db_sess, page=1, limit=5)

    assert {campaign.id for campaign in page} == expected_ids
    assert has_next is False


@pytest.mark.asyncio(loop_scope="session")
async def test_list_returns_empty_page_when_no_campaigns(campaign_service):
    async with get_db_session() as db_sess:
        page, has_next = await campaign_service.list(db_sess, page=1, limit=5)

    assert page == []
    assert has_next is False


@pytest.mark.asyncio(loop_scope="session")
async def test_list_filters_by_name_substring_case_insensitively(campaign_service):
    requests = [
        make_campaign_create(name="Summer Launch"),
        make_campaign_create(name="Winter Sale"),
        make_campaign_create(name="summer recap"),
    ]

    created = []
    async with get_db_session() as db_sess:
        for request in requests:
            created.append(await campaign_service.create(request, db_sess))
            await asyncio.sleep(0.001)

    async with get_db_session() as db_sess:
        page, has_next = await campaign_service.list(db_sess, name="SUMMER")

    assert [campaign.id for campaign in page] == [created[2].id, created[0].id]
    assert has_next is False


@pytest.mark.asyncio(loop_scope="session")
async def test_list_treats_like_wildcards_as_literals(campaign_service):
    literal = make_campaign_create(name="100% organic")
    wildcard_lookalike = make_campaign_create(name="100x organic")

    async with get_db_session() as db_sess:
        literal_campaign = await campaign_service.create(literal, db_sess)
        await campaign_service.create(wildcard_lookalike, db_sess)

    async with get_db_session() as db_sess:
        page, _ = await campaign_service.list(db_sess, name="%")

    assert [campaign.id for campaign in page] == [literal_campaign.id]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_returns_empty_page_when_name_does_not_match(campaign_service):
    await _seed(campaign_service, 2)

    async with get_db_session() as db_sess:
        page, has_next = await campaign_service.list(db_sess, name="no-such-name")

    assert page == []
    assert has_next is False


@pytest.mark.asyncio(loop_scope="session")
async def test_list_sorts_by_created_at_ascending(campaign_service):
    campaigns = await _seed(campaign_service, 3)

    async with get_db_session() as db_sess:
        page, _ = await campaign_service.list(
            db_sess,
            sort_by=CampaignSortField.CREATED_AT,
            sort_order=SortOrder.ASC,
        )

    assert [campaign.id for campaign in page] == [c.id for c in campaigns]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_sorts_by_created_at_descending(campaign_service):
    campaigns = await _seed(campaign_service, 3)

    async with get_db_session() as db_sess:
        page, _ = await campaign_service.list(
            db_sess,
            sort_by=CampaignSortField.CREATED_AT,
            sort_order=SortOrder.DESC,
        )

    assert [campaign.id for campaign in page] == [c.id for c in reversed(campaigns)]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_sorts_by_updated_at(campaign_service):
    campaigns = await _seed(campaign_service, 3)
    oldest = campaigns[0]

    async with get_db_session() as db_sess:
        await campaign_service.update(
            oldest.id,
            CampaignUpdate(description="updated"),
            db_sess,
        )

    async with get_db_session() as db_sess:
        page, _ = await campaign_service.list(
            db_sess,
            sort_by=CampaignSortField.UPDATED_AT,
            sort_order=SortOrder.DESC,
        )

    assert [campaign.id for campaign in page] == [
        oldest.id,
        campaigns[2].id,
        campaigns[1].id,
    ]

    async with get_db_session() as db_sess:
        page, _ = await campaign_service.list(
            db_sess,
            sort_by=CampaignSortField.UPDATED_AT,
            sort_order=SortOrder.ASC,
        )

    assert [campaign.id for campaign in page] == [
        campaigns[1].id,
        campaigns[2].id,
        oldest.id,
    ]
