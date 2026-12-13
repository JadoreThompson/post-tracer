import uuid

from campaign.schema import CampaignCreate


def make_campaign_create(**overrides) -> CampaignCreate:
    suffix = uuid.uuid4().hex
    values = {
        "name": f"campaign-{suffix}",
        "description": f"description-{suffix}",
    }
    values.update(overrides)
    return CampaignCreate(**values)
