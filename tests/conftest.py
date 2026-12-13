import os
import shutil
import tempfile
from pathlib import Path

# Point the app at a throwaway SQLite database before config/db modules load.
_TEST_DB_DIR = Path(tempfile.mkdtemp(prefix="media-manager-tests-"))
os.environ["DATABASE_URL"] = (
    f"sqlite+aiosqlite:///{(_TEST_DB_DIR / 'test.db').as_posix()}"
)

import pytest
import pytest_asyncio
from sqlalchemy import delete

from campaign.model import Campaign
from campaign.service import CampaignService
from core.db.client import DB_ENGINE
from core.db.model import Base
from core.db.session import get_db_session


@pytest_asyncio.fixture(scope="session", loop_scope="session", autouse=True)
async def setup_db():
    async with DB_ENGINE.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    await DB_ENGINE.dispose()
    shutil.rmtree(_TEST_DB_DIR, ignore_errors=True)


@pytest_asyncio.fixture(loop_scope="session", autouse=True)
async def clean_campaigns():
    async with get_db_session() as db_sess:
        await db_sess.execute(delete(Campaign))

    yield

    async with get_db_session() as db_sess:
        await db_sess.execute(delete(Campaign))


@pytest.fixture
def campaign_service() -> CampaignService:
    return CampaignService()
