from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from campaign.service import CampaignService
from core.db.session import get_db_session
from post.service.analytics import PostAnalyticsService
from post.service.post import PostService


def get_campaign_service() -> CampaignService:
    return CampaignService()


def get_post_service() -> PostService:
    return PostService(get_campaign_service())


def get_post_analytics_service() -> PostAnalyticsService:
    return PostAnalyticsService(
        get_post_service(),
        get_campaign_service(),
    )


async def get_db_session_dep() -> AsyncGenerator[AsyncSession, None]:
    async with get_db_session() as session:
        yield session
