import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .enums import CampaignSortField, SortOrder
from .exc import CampaignNotFoundException
from .model import Campaign
from .schema import CampaignCreate, CampaignResponse, CampaignUpdate


class CampaignService:
    async def create(
        self, request: CampaignCreate, db_sess: AsyncSession
    ) -> CampaignResponse:
        campaign = Campaign(
            name=request.name,
            description=request.description,
            analytics_enabled=request.analytics_enabled,
        )
        db_sess.add(campaign)
        await db_sess.flush()
        await db_sess.refresh(campaign)
        return CampaignResponse.from_model(campaign)

    async def get(self, id: uuid.UUID, db_sess: AsyncSession) -> CampaignResponse:
        campaign = await db_sess.get(Campaign, id)
        if campaign is None:
            raise CampaignNotFoundException()
        return CampaignResponse.from_model(campaign)

    async def list_analytics_enabled_ids(
        self, db_sess: AsyncSession
    ) -> list[uuid.UUID]:
        result = await db_sess.execute(
            select(Campaign.id).where(Campaign.analytics_enabled.is_(True))
        )
        return list(result.scalars().all())

    async def list(
        self,
        db_sess: AsyncSession,
        *,
        name: str | None = None,
        sort_by: CampaignSortField = CampaignSortField.CREATED_AT,
        sort_order: SortOrder = SortOrder.DESC,
        page: int = 1,
        limit: int = 50,
    ) -> tuple[list[CampaignResponse], bool]:
        sort_columns = {
            CampaignSortField.CREATED_AT: Campaign.created_at,
            CampaignSortField.UPDATED_AT: Campaign.updated_at,
        }
        sort_column = sort_columns[sort_by]
        order = sort_column.asc() if sort_order == SortOrder.ASC else sort_column.desc()

        query = select(Campaign)
        if name is not None:
            query = query.where(Campaign.name.icontains(name, autoescape=True))

        result = await db_sess.execute(
            query.order_by(order, Campaign.id)
            .offset((page - 1) * limit)
            .limit(limit + 1)
        )
        campaigns = list(result.scalars().all())
        has_next = len(campaigns) > limit
        return (
            [CampaignResponse.from_model(campaign) for campaign in campaigns[:limit]],
            has_next,
        )

    async def update(
        self, id: uuid.UUID, request: CampaignUpdate, db_sess: AsyncSession
    ) -> CampaignResponse:
        campaign = await db_sess.get(Campaign, id)
        if campaign is None:
            raise CampaignNotFoundException()

        if request.name is not None:
            campaign.name = request.name

        if "description" in request.model_fields_set:
            campaign.description = request.description

        if request.analytics_enabled is not None:
            campaign.analytics_enabled = request.analytics_enabled

        await db_sess.flush()
        await db_sess.refresh(campaign)
        return CampaignResponse.from_model(campaign)

    async def delete(self, id: uuid.UUID, db_sess: AsyncSession) -> None:
        campaign = await db_sess.get(Campaign, id)
        if campaign is None:
            raise CampaignNotFoundException()
        await db_sess.delete(campaign)
        await db_sess.flush()
