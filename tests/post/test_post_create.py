import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from campaign.exc import CampaignNotFoundException
from core.db.session import get_db_session
from post.enums import Platform, PostStatus
from post.exc import PostAlreadyExistsException
from post.model import Post
from post.schema import PostCreate, PostResponse

from .util import as_utc, make_post_create, seed_campaign


@pytest.mark.asyncio(loop_scope="session")
async def test_create_persists_post_and_returns_it(
    post_service, campaign_service, fake_social_media
):
    uploaded_at = datetime(2025, 1, 2, tzinfo=UTC)
    fake_social_media.uploaded_at = uploaded_at
    campaign = await seed_campaign(campaign_service)
    request = make_post_create(campaign.id)

    async with get_db_session() as db_sess:
        post = await post_service.create(request, db_sess)

    assert isinstance(post, PostResponse)
    assert post.campaign_id == campaign.id
    assert post.platform == Platform.TIKTOK
    assert post.url == request.url
    assert post.status == PostStatus.ACTIVE
    assert as_utc(post.uploaded_at) == as_utc(uploaded_at)
    assert fake_social_media.calls == [request.url]

    async with get_db_session() as db_sess:
        stored = await db_sess.get(Post, post.id)

    assert stored is not None
    assert stored.campaign_id == campaign.id
    assert stored.platform == Platform.TIKTOK
    assert stored.url == request.url
    assert stored.status == PostStatus.ACTIVE
    assert as_utc(stored.uploaded_at) == as_utc(uploaded_at)


@pytest.mark.asyncio(loop_scope="session")
async def test_create_links_post_to_its_campaign(post_service, campaign_service):
    first = await seed_campaign(campaign_service)
    second = await seed_campaign(campaign_service)

    async with get_db_session() as db_sess:
        post = await post_service.create(make_post_create(second.id), db_sess)

    assert post.campaign_id == second.id
    assert post.campaign_id != first.id


@pytest.mark.asyncio(loop_scope="session")
async def test_create_trims_url_whitespace(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)
    request = make_post_create(
        campaign.id, url="  https://www.tiktok.com/@creator/video/123456  "
    )

    async with get_db_session() as db_sess:
        post = await post_service.create(request, db_sess)

    assert post.url == "https://www.tiktok.com/@creator/video/123456"


@pytest.mark.asyncio(loop_scope="session")
async def test_create_raises_when_campaign_is_missing(post_service):
    request = make_post_create(uuid.uuid4())

    with pytest.raises(CampaignNotFoundException):
        async with get_db_session() as db_sess:
            await post_service.create(request, db_sess)


@pytest.mark.asyncio(loop_scope="session")
async def test_create_raises_when_url_is_already_tracked(
    post_service, campaign_service
):
    campaign = await seed_campaign(campaign_service)
    request = make_post_create(campaign.id)

    async with get_db_session() as db_sess:
        await post_service.create(request, db_sess)

    duplicate = make_post_create(campaign.id, url=request.url)

    with pytest.raises(PostAlreadyExistsException):
        async with get_db_session() as db_sess:
            await post_service.create(duplicate, db_sess)


@pytest.mark.asyncio(loop_scope="session")
async def test_create_allows_same_url_in_different_campaigns(
    post_service, campaign_service
):
    first = await seed_campaign(campaign_service)
    second = await seed_campaign(campaign_service)
    url = "https://www.tiktok.com/@creator/video/987654321"

    async with get_db_session() as db_sess:
        first_post = await post_service.create(
            make_post_create(first.id, url=url), db_sess
        )
        second_post = await post_service.create(
            make_post_create(second.id, url=url), db_sess
        )

    assert first_post.id != second_post.id
    assert first_post.url == second_post.url == url
    assert first_post.campaign_id != second_post.campaign_id


@pytest.mark.parametrize(
    "url",
    [
        "not-a-url",
        "ftp://example.com/video",
        "https://",
        "/relative/path",
        "https://example.com/@creator/video/123",
    ],
)
def test_create_raises_validation_error_for_invalid_url(url):
    with pytest.raises(ValidationError):
        PostCreate(
            campaign_id=uuid.uuid4(),
            url=url,
        )


def test_create_raises_validation_error_when_url_is_blank():
    with pytest.raises(ValidationError):
        PostCreate(
            campaign_id=uuid.uuid4(),
            url="   ",
        )
