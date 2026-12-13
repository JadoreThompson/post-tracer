import uuid

import pytest

from core.db.session import get_db_session
from post.exc import PostNotFoundException
from post.model import Post

from .util import make_post_create, seed_campaign


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_removes_post(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)

    async with get_db_session() as db_sess:
        post = await post_service.create(make_post_create(campaign.id), db_sess)

    async with get_db_session() as db_sess:
        await post_service.delete(post.id, db_sess)

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Post, post.id)

    assert stored is None


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_removes_only_target_post(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)

    async with get_db_session() as db_sess:
        target = await post_service.create(make_post_create(campaign.id), db_sess)
        other = await post_service.create(make_post_create(campaign.id), db_sess)

    async with get_db_session() as db_sess:
        await post_service.delete(target.id, db_sess)

    async with get_db_session() as db_sess:
        deleted = await db_sess.get(Post, target.id)
        remaining = await db_sess.get(Post, other.id)

    assert deleted is None
    assert remaining is not None
    assert remaining.url == other.url


@pytest.mark.asyncio(loop_scope="session")
async def test_deleting_campaign_removes_its_posts(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)

    async with get_db_session() as db_sess:
        post = await post_service.create(make_post_create(campaign.id), db_sess)

    async with get_db_session() as db_sess:
        await campaign_service.delete(campaign.id, db_sess)

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Post, post.id)

    assert stored is None


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_raises_when_post_is_missing(post_service):
    with pytest.raises(PostNotFoundException):
        async with get_db_session() as db_sess:
            await post_service.delete(uuid.uuid4(), db_sess)
