import uuid

import pytest

from core.db.session import get_db_session
from post.enums import Platform
from post.exc import PostNotFoundException

from .util import make_post_create, seed_campaign


@pytest.mark.asyncio(loop_scope="session")
async def test_get_returns_post(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)
    request = make_post_create(campaign.id)

    async with get_db_session() as db_sess:
        created = await post_service.create(request, db_sess)

    async with get_db_session() as db_sess:
        post = await post_service.get(created.id, db_sess)

    assert post.id == created.id
    assert post.campaign_id == campaign.id
    assert post.platform == Platform.TIKTOK
    assert post.url == request.url


@pytest.mark.asyncio(loop_scope="session")
async def test_get_returns_correct_post_among_many(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)
    first = make_post_create(campaign.id)
    second = make_post_create(campaign.id)

    async with get_db_session() as db_sess:
        first_post = await post_service.create(first, db_sess)
        second_post = await post_service.create(second, db_sess)

    async with get_db_session() as db_sess:
        post = await post_service.get(second_post.id, db_sess)

    assert post.id == second_post.id
    assert post.id != first_post.id
    assert post.url == second.url


@pytest.mark.asyncio(loop_scope="session")
async def test_get_raises_when_post_is_missing(post_service):
    with pytest.raises(PostNotFoundException):
        async with get_db_session() as db_sess:
            await post_service.get(uuid.uuid4(), db_sess)
