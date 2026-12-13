import sqlalchemy as sa
from sqlalchemy.orm import mapped_column

from lib.util import get_uuid, get_datetime


def uuid_pk(**kw):
    """Helper function for UUID primary key columns."""
    return mapped_column(sa.UUID(as_uuid=True), primary_key=True, default=get_uuid, **kw)


def datetime_tz(**kw):
    """Helper function for timezone-aware datetime columns."""
    if "nullable" not in kw:
        kw["nullable"] = False

    return mapped_column(sa.DateTime(timezone=True), default=get_datetime, **kw)
