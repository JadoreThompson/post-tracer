from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from campaign.model import Campaign

CampaignName = Annotated[
    str,
    StringConstraints(min_length=1, max_length=255, strip_whitespace=True),
]


class CampaignCreate(BaseModel):
    name: CampaignName = Field(..., min_length=1)
    description: str | None = None


class CampaignUpdate(BaseModel):
    name: CampaignName | None = None
    description: str | None = None


class CampaignResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, campaign: Campaign) -> "CampaignResponse":
        return cls(
            id=campaign.id,
            name=campaign.name,
            description=campaign.description,
            created_at=campaign.created_at,
            updated_at=campaign.updated_at,
        )
