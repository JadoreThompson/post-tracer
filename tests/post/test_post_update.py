import uuid

import pytest
from pydantic import ValidationError

from campaign.exc import CampaignNotFoundException
from core.db.session import get_db_session
from post.enums import Platform, PostStatus
from post.exc import PostAlreadyExistsException, PostNotFoundException
from post.model import Post
from post.schema import PostUpdate

from .util import as_utc, make_post_create, make_uploaded_at, seed_campaign


@pytest.mark.asyncio(loop_scope="session")
async def test_update_changes_url(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)

    async with get_db_session() as db_sess:
        post = await post_service.create(make_post_create(campaign.id), db_sess)

    new_url = "https://www.tiktok.com/@creator/video/1000000001"
    async with get_db_session() as db_sess:
        result = await post_service.update(
            post.id, PostUpdate(url=new_url), db_sess
        )

    assert result.id == post.id
    assert result.url == new_url
    assert result.platform == Platform.TIKTOK

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Post, post.id)

    assert stored.url == new_url


def test_update_rejects_unsupported_platform_url():
    with pytest.raises(ValidationError):
        PostUpdate(url="https://example.com/@creator/video/123")


@pytest.mark.asyncio(loop_scope="session")
async def test_update_changes_uploaded_at(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)

    async with get_db_session() as db_sess:
        post = await post_service.create(make_post_create(campaign.id), db_sess)

    new_uploaded_at = make_uploaded_at(days_ago=10)
    async with get_db_session() as db_sess:
        result = await post_service.update(
            post.id,
            PostUpdate(uploaded_at=new_uploaded_at),
            db_sess,
        )

    assert as_utc(result.uploaded_at) == as_utc(new_uploaded_at)

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Post, post.id)

    assert as_utc(stored.uploaded_at) == as_utc(new_uploaded_at)


@pytest.mark.asyncio(loop_scope="session")
async def test_update_moves_post_to_another_campaign(
    post_service, campaign_service
):
    first = await seed_campaign(campaign_service)
    second = await seed_campaign(campaign_service)

    async with get_db_session() as db_sess:
        post = await post_service.create(make_post_create(first.id), db_sess)

    async with get_db_session() as db_sess:
        result = await post_service.update(
            post.id,
            PostUpdate(campaign_id=second.id),
            db_sess,
        )

    assert result.campaign_id == second.id

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Post, post.id)

    assert stored.campaign_id == second.id


@pytest.mark.asyncio(loop_scope="session")
async def test_update_keeps_fields_that_are_not_provided(
    post_service, campaign_service
):
    campaign = await seed_campaign(campaign_service)
    request = make_post_create(campaign.id)

    async with get_db_session() as db_sess:
        post = await post_service.create(request, db_sess)

    async with get_db_session() as db_sess:
        result = await post_service.update(post.id, PostUpdate(), db_sess)

    assert result.campaign_id == campaign.id
    assert result.platform == Platform.TIKTOK
    assert result.url == request.url
    assert as_utc(result.uploaded_at) == as_utc(post.uploaded_at)


@pytest.mark.asyncio(loop_scope="session")
async def test_update_allows_keeping_the_same_url(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)
    request = make_post_create(campaign.id)

    async with get_db_session() as db_sess:
        post = await post_service.create(request, db_sess)

    async with get_db_session() as db_sess:
        result = await post_service.update(
            post.id,
            PostUpdate(url=request.url, uploaded_at=make_uploaded_at(days_ago=5)),
            db_sess,
        )

    assert result.url == request.url


@pytest.mark.asyncio(loop_scope="session")
async def test_update_raises_when_url_belongs_to_another_post(
    post_service, campaign_service
):
    campaign = await seed_campaign(campaign_service)

    async with get_db_session() as db_sess:
        first = await post_service.create(make_post_create(campaign.id), db_sess)
        second = await post_service.create(make_post_create(campaign.id), db_sess)

    with pytest.raises(PostAlreadyExistsException):
        async with get_db_session() as db_sess:
            await post_service.update(
                second.id,
                PostUpdate(url=first.url),
                db_sess,
            )


@pytest.mark.asyncio(loop_scope="session")
async def test_update_raises_when_url_exists_on_another_platform(
    post_service, campaign_service
):
    campaign = await seed_campaign(campaign_service)
    shared_url = "https://www.tiktok.com/@creator/video/1000000002"

    async with get_db_session() as db_sess:
        await post_service.create(
            make_post_create(campaign.id, url=shared_url),
            db_sess,
        )
        second = await post_service.create(
            make_post_create(campaign.id),
            db_sess,
        )

    with pytest.raises(PostAlreadyExistsException):
        async with get_db_session() as db_sess:
            await post_service.update(
                second.id,
                PostUpdate(url=shared_url),
                db_sess,
            )


@pytest.mark.asyncio(loop_scope="session")
async def test_update_allows_url_used_in_another_campaign(
    post_service, campaign_service
):
    first = await seed_campaign(campaign_service)
    second = await seed_campaign(campaign_service)
    shared_url = "https://www.tiktok.com/@creator/video/1000000003"

    async with get_db_session() as db_sess:
        await post_service.create(
            make_post_create(first.id, url=shared_url), db_sess
        )
        second_post = await post_service.create(
            make_post_create(second.id), db_sess
        )

    async with get_db_session() as db_sess:
        result = await post_service.update(
            second_post.id,
            PostUpdate(url=shared_url),
            db_sess,
        )

    assert result.campaign_id == second.id
    assert result.url == shared_url


@pytest.mark.asyncio(loop_scope="session")
async def test_update_raises_when_moving_to_campaign_with_same_url(
    post_service, campaign_service
):
    first = await seed_campaign(campaign_service)
    second = await seed_campaign(campaign_service)
    shared_url = "https://www.tiktok.com/@creator/video/1000000004"

    async with get_db_session() as db_sess:
        await post_service.create(
            make_post_create(first.id, url=shared_url), db_sess
        )
        second_post = await post_service.create(
            make_post_create(second.id, url=shared_url), db_sess
        )

    with pytest.raises(PostAlreadyExistsException):
        async with get_db_session() as db_sess:
            await post_service.update(
                second_post.id,
                PostUpdate(campaign_id=first.id),
                db_sess,
            )


@pytest.mark.asyncio(loop_scope="session")
async def test_set_status_persists_status(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)

    async with get_db_session() as db_sess:
        post = await post_service.create(make_post_create(campaign.id), db_sess)

    async with get_db_session() as db_sess:
        result = await post_service.set_status(
            post.id, PostStatus.NOT_FOUND, db_sess
        )

    assert result.status == PostStatus.NOT_FOUND

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Post, post.id)

    assert stored.status == PostStatus.NOT_FOUND


@pytest.mark.asyncio(loop_scope="session")
async def test_set_status_raises_when_post_is_missing(post_service):
    with pytest.raises(PostNotFoundException):
        async with get_db_session() as db_sess:
            await post_service.set_status(
                uuid.uuid4(), PostStatus.NOT_FOUND, db_sess
            )


@pytest.mark.asyncio(loop_scope="session")
async def test_update_raises_when_post_is_missing(post_service):
    with pytest.raises(PostNotFoundException):
        async with get_db_session() as db_sess:
            await post_service.update(
                uuid.uuid4(),
                PostUpdate(url="https://www.tiktok.com/@creator/video/1000000005"),
                db_sess,
            )


@pytest.mark.asyncio(loop_scope="session")
async def test_update_raises_when_target_campaign_is_missing(
    post_service, campaign_service
):
    campaign = await seed_campaign(campaign_service)

    async with get_db_session() as db_sess:
        post = await post_service.create(make_post_create(campaign.id), db_sess)

    with pytest.raises(CampaignNotFoundException):
        async with get_db_session() as db_sess:
            await post_service.update(
                post.id,
                PostUpdate(campaign_id=uuid.uuid4()),
                db_sess,
            )
