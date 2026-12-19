from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from campaign.service import CampaignService
from core.db.session import get_db_session
from post.enums import Platform
from post.service.analytics.service import PostAnalyticsService
from post.service.post import PostService
from socialmedia.base import SocialMedia
from socialmedia.factory import get_tiktok_provider


def get_campaign_service() -> CampaignService:
    return CampaignService()


def get_platforms() -> dict[Platform, SocialMedia]:
    return {Platform.TIKTOK: get_tiktok_provider()}


def get_post_service(
    campaign_service: CampaignService = Depends(get_campaign_service),
    platforms: dict[Platform, SocialMedia] = Depends(get_platforms),
) -> PostService:
    return PostService(campaign_service, platforms)


def get_post_analytics_service(
    post_service: PostService = Depends(get_post_service),
    campaign_service: CampaignService = Depends(get_campaign_service),
) -> PostAnalyticsService:
    return PostAnalyticsService(
        post_service,
        campaign_service,
    )


async def get_db_session_dep() -> AsyncGenerator[AsyncSession, None]:
    async with get_db_session() as session:
        yield session
