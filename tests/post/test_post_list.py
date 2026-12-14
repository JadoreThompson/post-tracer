import pytest

from core.db.session import get_db_session
from post.enums import Platform, PostSortField, SortOrder
from post.schema import PostUpdate

from .util import make_post_create, make_uploaded_at, seed_campaign


async def _seed(post_service, campaign_id, count: int):
    posts = []
    async with get_db_session() as db_sess:
        for index in range(count):
            request = make_post_create(campaign_id)
            post = await post_service.create(request, db_sess)
            post = await post_service.update(
                post.id,
                PostUpdate(
                    uploaded_at=make_uploaded_at(days_ago=count - index)
                ),
                db_sess,
            )
            posts.append(post)
    return posts


@pytest.mark.asyncio(loop_scope="session")
async def test_list_returns_page_and_signals_next_page(
    post_service, campaign_service
):
    campaign = await seed_campaign(campaign_service)
    posts = await _seed(post_service, campaign.id, 3)

    async with get_db_session() as db_sess:
        page, has_next = await post_service.list(db_sess, page=1, limit=2)

    assert len(page) == 2
    assert {post.id for post in page} <= {post.id for post in posts}
    assert has_next is True


@pytest.mark.asyncio(loop_scope="session")
async def test_list_returns_second_page_without_overlap(
    post_service, campaign_service
):
    campaign = await seed_campaign(campaign_service)
    posts = await _seed(post_service, campaign.id, 3)
    expected_ids = {post.id for post in posts}

    async with get_db_session() as db_sess:
        first, _ = await post_service.list(db_sess, page=1, limit=2)

    async with get_db_session() as db_sess:
        second, has_next = await post_service.list(db_sess, page=2, limit=2)

    first_ids = {post.id for post in first}
    second_ids = {post.id for post in second}

    assert first_ids | second_ids == expected_ids
    assert first_ids.isdisjoint(second_ids)
    assert has_next is False


@pytest.mark.asyncio(loop_scope="session")
async def test_list_returns_empty_page_when_there_are_no_posts(post_service):
    async with get_db_session() as db_sess:
        page, has_next = await post_service.list(db_sess, page=1, limit=5)

    assert page == []
    assert has_next is False


@pytest.mark.asyncio(loop_scope="session")
async def test_list_filters_by_campaign(post_service, campaign_service):
    first_campaign = await seed_campaign(campaign_service)
    second_campaign = await seed_campaign(campaign_service)
    first_posts = await _seed(post_service, first_campaign.id, 2)
    await _seed(post_service, second_campaign.id, 1)

    async with get_db_session() as db_sess:
        page, has_next = await post_service.list(
            db_sess, campaign_id=first_campaign.id
        )

    assert {post.id for post in page} == {post.id for post in first_posts}
    assert has_next is False


@pytest.mark.asyncio(loop_scope="session")
async def test_list_filters_by_platform(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)
    posts = await _seed(post_service, campaign.id, 2)

    async with get_db_session() as db_sess:
        page, has_next = await post_service.list(
            db_sess, platform=Platform.TIKTOK
        )

    assert {post.id for post in page} == {post.id for post in posts}
    assert has_next is False

    async with get_db_session() as db_sess:
        page, has_next = await post_service.list(
            db_sess, platform=Platform.INSTAGRAM
        )

    assert page == []
    assert has_next is False


@pytest.mark.asyncio(loop_scope="session")
async def test_list_sorts_by_uploaded_at_ascending(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)
    posts = await _seed(post_service, campaign.id, 3)

    async with get_db_session() as db_sess:
        page, _ = await post_service.list(
            db_sess,
            sort_by=PostSortField.UPLOADED_AT,
            sort_order=SortOrder.ASC,
        )

    assert [post.id for post in page] == [post.id for post in posts]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_sorts_by_uploaded_at_descending(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)
    posts = await _seed(post_service, campaign.id, 3)

    async with get_db_session() as db_sess:
        page, _ = await post_service.list(
            db_sess,
            sort_by=PostSortField.UPLOADED_AT,
            sort_order=SortOrder.DESC,
        )

    assert [post.id for post in page] == [post.id for post in reversed(posts)]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_sorts_by_created_at_ascending(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)
    posts = await _seed(post_service, campaign.id, 3)

    async with get_db_session() as db_sess:
        page, _ = await post_service.list(
            db_sess,
            sort_by=PostSortField.CREATED_AT,
            sort_order=SortOrder.ASC,
        )

    assert [post.id for post in page] == [post.id for post in posts]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_sorts_by_updated_at(post_service, campaign_service):
    campaign = await seed_campaign(campaign_service)
    posts = await _seed(post_service, campaign.id, 3)
    oldest = posts[0]

    async with get_db_session() as db_sess:
        await post_service.update(
            oldest.id,
            PostUpdate(url="https://www.tiktok.com/@creator/video/1000000006"),
            db_sess,
        )

    async with get_db_session() as db_sess:
        page, _ = await post_service.list(
            db_sess,
            sort_by=PostSortField.UPDATED_AT,
            sort_order=SortOrder.DESC,
        )

    assert [post.id for post in page] == [
        oldest.id,
        posts[2].id,
        posts[1].id,
    ]
