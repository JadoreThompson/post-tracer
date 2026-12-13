import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from campaign.service import CampaignService

from .enums import Platform, PostSortField, SortOrder
from .exc import PostAlreadyExistsException, PostNotFoundException
from .model import Post
from .schema import PostCreate, PostResponse, PostUpdate


class PostService:
    def __init__(self, campaign_service: CampaignService | None = None):
        self.campaign_service = campaign_service or CampaignService()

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

    async def create(
        self, request: PostCreate, db_sess: AsyncSession
    ) -> PostResponse:
        await self.campaign_service.get(request.campaign_id, db_sess)
        await self._ensure_url_is_available(
            db_sess, request.campaign_id, request.url
        )

        post = Post(
            campaign_id=request.campaign_id,
            platform=request.platform,
            url=request.url,
            uploaded_at=request.uploaded_at,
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

        if request.platform is not None:
            post.platform = request.platform

        if request.url is not None:
            post.url = request.url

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
