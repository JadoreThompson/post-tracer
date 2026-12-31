import uuid
from collections.abc import Mapping

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from campaign.service import CampaignService
from socialmedia.base import SocialMedia
from socialmedia.exc import SocialMediaResponseException
from socialmedia.schema import SocialMediaPost

from post.enums import Platform, PostSortField, PostStatus, SortOrder
from post.exc import (
    PostAlreadyExistsException,
    PostNotFoundException,
    UnsupportedPlatformException,
)
from post.model import Post
from post.util import detect_platform
from post.schema import PostCreate, PostResponse, PostUpdate


class PostService:
    def __init__(
        self,
        campaign_service: CampaignService,
        platforms: Mapping[Platform, SocialMedia],
    ):
        self.campaign_service = campaign_service
        self.platforms = dict(platforms)

    def _get_platform_client(self, platform: Platform) -> SocialMedia:
        client = self.platforms.get(platform)
        if client is None:
            raise UnsupportedPlatformException(platform.value)
        return client

    async def fetch_post_by_url(self, url: str) -> SocialMediaPost:
        """Fetch the latest post data for a URL without persisting it."""
        platform = detect_platform(url)
        client = self._get_platform_client(platform)
        return await client.get_post(url)

    async def _ensure_url_is_available(
        self,
        db_sess: AsyncSession,
        campaign_id: uuid.UUID,
        url: str,
        *,
        exclude_id: uuid.UUID | None = None,
    ) -> None:
        query = select(Post.id).where(
            Post.campaign_id == campaign_id,
            Post.url == url,
        )
        if exclude_id is not None:
            query = query.where(Post.id != exclude_id)

        if await db_sess.scalar(query) is not None:
            raise PostAlreadyExistsException()

    async def list_all(
        self,
        db_sess: AsyncSession,
        *,
        campaign_id: uuid.UUID | None = None,
    ) -> list[PostResponse]:
        query = select(Post)
        if campaign_id is not None:
            query = query.where(Post.campaign_id == campaign_id)

        result = await db_sess.execute(query.order_by(Post.created_at, Post.id))
        return [
            PostResponse.from_model(post) for post in result.scalars().all()
        ]

    async def list_analytics_enabled(
        self, db_sess: AsyncSession
    ) -> list[PostResponse]:
        """List posts whose campaign has analytics polling enabled."""
        campaign_ids = await self.campaign_service.list_analytics_enabled_ids(
            db_sess
        )
        if not campaign_ids:
            return []

        result = await db_sess.execute(
            select(Post)
            .where(Post.campaign_id.in_(campaign_ids))
            .order_by(Post.created_at, Post.id)
        )
        return [
            PostResponse.from_model(post) for post in result.scalars().all()
        ]

    async def create(
        self, request: PostCreate, db_sess: AsyncSession
    ) -> PostResponse:
        await self.campaign_service.get(request.campaign_id, db_sess)
        await self._ensure_url_is_available(
            db_sess, request.campaign_id, request.url
        )

        platform = detect_platform(request.url)
        client = self._get_platform_client(platform)
        fetched = await client.get_post(request.url)
        if fetched.uploaded_at is None:
            raise SocialMediaResponseException(
                "Social media response did not include uploaded_at"
            )

        post = Post(
            campaign_id=request.campaign_id,
            platform=platform,
            url=request.url,
            status=PostStatus.ACTIVE,
            uploaded_at=fetched.uploaded_at,
        )
        db_sess.add(post)
        await db_sess.flush()
        await db_sess.refresh(post)
        return PostResponse.from_model(post)

    async def get(self, id: uuid.UUID, db_sess: AsyncSession) -> PostResponse:
        post = await db_sess.get(Post, id)
        if post is None:
            raise PostNotFoundException()
        return PostResponse.from_model(post)

    async def list(
        self,
        db_sess: AsyncSession,
        *,
        campaign_id: uuid.UUID | None = None,
        platform: Platform | None = None,
        sort_by: PostSortField = PostSortField.UPLOADED_AT,
        sort_order: SortOrder = SortOrder.DESC,
        page: int = 1,
        limit: int = 50,
    ) -> tuple[list[PostResponse], bool]:
        sort_columns = {
            PostSortField.UPLOADED_AT: Post.uploaded_at,
            PostSortField.CREATED_AT: Post.created_at,
            PostSortField.UPDATED_AT: Post.updated_at,
        }
        sort_column = sort_columns[sort_by]
        order = sort_column.asc() if sort_order == SortOrder.ASC else sort_column.desc()

        query = select(Post)
        if campaign_id is not None:
            query = query.where(Post.campaign_id == campaign_id)
        if platform is not None:
            query = query.where(Post.platform == platform)

        result = await db_sess.execute(
            query.order_by(order, Post.id)
            .offset((page - 1) * limit)
            .limit(limit + 1)
        )
        posts = list(result.scalars().all())
        has_next = len(posts) > limit
        return (
            [PostResponse.from_model(post) for post in posts[:limit]],
            has_next,
        )

    async def set_status(
        self,
        id: uuid.UUID,
        status: PostStatus,
        db_sess: AsyncSession,
    ) -> PostResponse:
        post = await db_sess.get(Post, id)
        if post is None:
            raise PostNotFoundException()
        post.status = status
        await db_sess.flush()
        await db_sess.refresh(post)
        return PostResponse.from_model(post)

    async def update(
        self, id: uuid.UUID, request: PostUpdate, db_sess: AsyncSession
    ) -> PostResponse:
        post = await db_sess.get(Post, id)
        if post is None:
            raise PostNotFoundException()

        if request.campaign_id is not None:
            await self.campaign_service.get(request.campaign_id, db_sess)

        if request.campaign_id is not None or request.url is not None:
            await self._ensure_url_is_available(
                db_sess,
                request.campaign_id or post.campaign_id,
                request.url or post.url,
                exclude_id=id,
            )

        if request.campaign_id is not None:
            post.campaign_id = request.campaign_id

        if request.url is not None:
            post.url = request.url
            post.platform = detect_platform(request.url)

        if request.uploaded_at is not None:
            post.uploaded_at = request.uploaded_at

        await db_sess.flush()
        await db_sess.refresh(post)
        return PostResponse.from_model(post)

    async def delete(self, id: uuid.UUID, db_sess: AsyncSession) -> None:
        post = await db_sess.get(Post, id)
        if post is None:
            raise PostNotFoundException()
        await db_sess.delete(post)
        await db_sess.flush()
