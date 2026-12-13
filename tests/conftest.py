import os
import shutil
import tempfile
from pathlib import Path

# Point the app at a throwaway SQLite database before config/db modules load.
_TEST_DB_DIR = Path(tempfile.mkdtemp(prefix="media-manager-tests-"))
os.environ["DATABASE_URL"] = (
    f"sqlite+aiosqlite:///{(_TEST_DB_DIR / 'test.db').as_posix()}"
)

import httpx
import pytest
import pytest_asyncio
from asgi_lifespan import LifespanManager
from sqlalchemy import delete

from campaign.model import Campaign
from campaign.service import CampaignService
from core.db.client import DB_ENGINE
from core.db.model import Base
from core.db.session import get_db_session
from post.model import Post
from post.service import PostService


# Infrastructure Fixtures
@pytest_asyncio.fixture(scope="session", loop_scope="session", autouse=True)
async def setup_db():
    async with DB_ENGINE.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    await DB_ENGINE.dispose()
    shutil.rmtree(_TEST_DB_DIR, ignore_errors=True)


# Module Services Fixtures
@pytest.fixture
def campaign_service() -> CampaignService:
    return CampaignService()


@pytest.fixture
def post_service() -> PostService:
    return PostService()


@pytest_asyncio.fixture(loop_scope="session", autouse=True)
async def clean_campaigns():
    async with get_db_session() as db_sess:
        await db_sess.execute(delete(Campaign))

    yield

    async with get_db_session() as db_sess:
        await db_sess.execute(delete(Campaign))


@pytest_asyncio.fixture(loop_scope="session", autouse=True)
async def clean_posts():
    async with get_db_session() as db_sess:
        await db_sess.execute(delete(Post))

    yield

    async with get_db_session() as db_sess:
        await db_sess.execute(delete(Post))


@pytest_asyncio.fixture(loop_scope="session")
async def fastapi_client():
    from api.app import app

    async with LifespanManager(app=app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as ac:
            yield ac
