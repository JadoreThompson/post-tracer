import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import (
    get_db_session_dep,
    get_post_analytics_service,
    get_post_service,
)
from api.schema import PaginatedResponse
from .service.analytics.service import PostAnalyticsService
from .enums import Platform, PostSortField, SortOrder
from .schema import (
    DashboardResponse,
    PostAnalyticsResponse,
    PostCreate,
    PostResponse,
    PostUpdate,
    PostUrlAnalyticsRequest,
    PostUrlAnalyticsResponse,
)
from .service.post import PostService

router = APIRouter(prefix="/api/v1/posts", tags=["Posts"])


@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    body: PostCreate,
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: PostService = Depends(get_post_service),
):
    post = await service.create(body, db_sess)
    return post


@router.get("/", response_model=PaginatedResponse[PostResponse])
async def list_posts(
    campaign_id: uuid.UUID | None = Query(
        None,
        description="Only return posts belonging to this campaign.",
    ),
    platform: Platform | None = Query(
        None,
        description="Only return posts published on this platform.",
    ),
    sort_by: PostSortField = Query(PostSortField.UPLOADED_AT),
    sort_order: SortOrder = Query(SortOrder.DESC),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: PostService = Depends(get_post_service),
):
    posts, has_next = await service.list(
        db_sess,
        campaign_id=campaign_id,
        platform=platform,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        limit=size,
    )
    return PaginatedResponse[PostResponse](
        page=page,
        size=size,
        data=posts,
        has_next=has_next,
    )


@router.post("/analytics", response_model=PostUrlAnalyticsResponse)
async def fetch_post_analytics(
    body: PostUrlAnalyticsRequest,
    service: PostAnalyticsService = Depends(get_post_analytics_service),
):
    return await service.fetch_url_analytics(body.url)


@router.get("/analytics/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    campaign_id: uuid.UUID | None = Query(
        None,
        description="Only include posts belonging to this campaign.",
    ),
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: PostAnalyticsService = Depends(get_post_analytics_service),
):
    return await service.get_dashboard(db_sess, campaign_id=campaign_id)


@router.get("/{id}", response_model=PostResponse)
async def get_post(
    id: uuid.UUID,
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: PostService = Depends(get_post_service),
):
    post = await service.get(id, db_sess)
    return post


@router.get("/{id}/analytics", response_model=PostAnalyticsResponse)
async def get_post_analytics(
    id: uuid.UUID,
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: PostAnalyticsService = Depends(get_post_analytics_service),
):
    return await service.get_post_analytics(id, db_sess)


@router.patch("/{id}", response_model=PostResponse)
async def update_post(
    id: uuid.UUID,
    body: PostUpdate,
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: PostService = Depends(get_post_service),
):
    post = await service.update(id, body, db_sess)
    return post


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    id: uuid.UUID,
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: PostService = Depends(get_post_service),
):
    await service.delete(id, db_sess)
