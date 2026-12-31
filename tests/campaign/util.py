import uuid

from campaign.schema import CampaignCreate

CAMPAIGN_RESPONSE_FIELDS = {
    "id",
    "name",
    "description",
    "analytics_enabled",
    "created_at",
    "updated_at",
}


def make_campaign_create(**overrides) -> CampaignCreate:
    suffix = uuid.uuid4().hex
    values = {
        "name": f"campaign-{suffix}",
        "description": f"description-{suffix}",
    }
    values.update(overrides)
    return CampaignCreate(**values)


def make_campaign_payload(**overrides) -> dict:
    suffix = uuid.uuid4().hex
    values = {
        "name": f"campaign-{suffix}",
        "description": f"description-{suffix}",
    }
    values.update(overrides)
    return values


async def create_campaign(client, **overrides) -> dict:
    response = await client.post(
        "/api/v1/campaigns/",
        json=make_campaign_payload(**overrides),
    )
    assert response.status_code == 201, response.text
    return response.json()
