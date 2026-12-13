import uuid
from datetime import datetime, UTC


def get_uuid() -> uuid.UUID:
    return uuid.uuid4()


def get_datetime():
    return datetime.now(tz=UTC)
