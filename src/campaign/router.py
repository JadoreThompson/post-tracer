import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_campaign_service, get_db_session_dep
from api.schema import PaginatedResponse
from .enums import CampaignSortField, SortOrder
from .schema import CampaignCreate, CampaignResponse, CampaignUpdate
from .service import CampaignService

router = APIRouter(prefix="/api/v1/campaigns", tags=["Campaigns"])


@router.post("/", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
async def create_campaign(
    body: CampaignCreate,
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: CampaignService = Depends(get_campaign_service),
):
    campaign = await service.create(body, db_sess)
    return campaign


@router.get("/", response_model=PaginatedResponse[CampaignResponse])
async def list_campaigns(
    name: str | None = Query(
        None,
        min_length=1,
        max_length=255,
        description="Case-insensitive substring match on the campaign name.",
    ),
    sort_by: CampaignSortField = Query(CampaignSortField.CREATED_AT),
    sort_order: SortOrder = Query(SortOrder.DESC),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: CampaignService = Depends(get_campaign_service),
):
    campaigns, has_next = await service.list(
        db_sess,
        name=name,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        limit=size,
    )
    return PaginatedResponse[CampaignResponse](
        page=page,
        size=size,
        data=campaigns,
        has_next=has_next,
    )


@router.get("/{id}", response_model=CampaignResponse)
async def get_campaign(
    id: uuid.UUID,
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: CampaignService = Depends(get_campaign_service),
):
    campaign = await service.get(id, db_sess)
    return campaign


@router.patch("/{id}", response_model=CampaignResponse)
async def update_campaign(
    id: uuid.UUID,
    body: CampaignUpdate,
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: CampaignService = Depends(get_campaign_service),
):
    campaign = await service.update(id, body, db_sess)
    return campaign


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_campaign(
    id: uuid.UUID,
    db_sess: AsyncSession = Depends(get_db_session_dep),
    service: CampaignService = Depends(get_campaign_service),
):
    await service.delete(id, db_sess)
