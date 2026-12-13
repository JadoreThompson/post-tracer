import uuid
from datetime import UTC, datetime, timedelta

from campaign.schema import CampaignCreate, CampaignResponse
from core.db.session import get_db_session
from post.enums import Platform
from post.schema import PostCreate

POST_RESPONSE_FIELDS = {
    "id",
    "campaign_id",
    "platform",
    "url",
    "uploaded_at",
    "created_at",
    "updated_at",
}


def make_uploaded_at(days_ago: int = 1) -> datetime:
    return datetime.now(UTC) - timedelta(days=days_ago)


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def make_post_create(campaign_id: uuid.UUID, **overrides) -> PostCreate:
    suffix = uuid.uuid4().hex
    values = {
        "campaign_id": campaign_id,
        "platform": Platform.TIKTOK,
        "url": f"https://www.tiktok.com/@creator/video/{suffix}",
        "uploaded_at": make_uploaded_at(),
    }
    values.update(overrides)
    return PostCreate(**values)


def make_post_payload(campaign_id: uuid.UUID, **overrides) -> dict:
    suffix = uuid.uuid4().hex
    values = {
        "campaign_id": str(campaign_id),
        "platform": Platform.TIKTOK.value,
        "url": f"https://www.tiktok.com/@creator/video/{suffix}",
        "uploaded_at": make_uploaded_at().isoformat(),
    }
    values.update(overrides)
    return values


async def create_campaign_for_posts(client, **overrides) -> dict:
    payload = {"name": f"campaign-{uuid.uuid4().hex}"}
    payload.update(overrides)

    response = await client.post("/api/v1/campaigns/", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


async def create_post(client, campaign_id: uuid.UUID, **overrides) -> dict:
    response = await client.post(
        "/api/v1/posts/",
        json=make_post_payload(campaign_id, **overrides),
    )
    assert response.status_code == 201, response.text
    return response.json()


async def seed_campaign(campaign_service) -> CampaignResponse:
    request = CampaignCreate(name=f"campaign-{uuid.uuid4().hex}")

    async with get_db_session() as db_sess:
        return await campaign_service.create(request, db_sess)
