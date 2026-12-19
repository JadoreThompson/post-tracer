import os
import shutil
import tempfile
from pathlib import Path

# Point the app at a throwaway SQLite database before config/db modules load.
_TEST_DB_DIR = Path(tempfile.mkdtemp(prefix="media-manager-tests-"))
os.environ["DATABASE_URL"] = (
    f"sqlite+aiosqlite:///{(_TEST_DB_DIR / 'test.db').as_posix()}"
)

from datetime import UTC, datetime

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
from post.enums import Platform
from post.model import Post
from post.service.post import PostService
from socialmedia.base import SocialMedia
from socialmedia.schema import SocialMediaPost


class FakeSocialMedia(SocialMedia):
    def __init__(self):
        self.uploaded_at = datetime.now(UTC)
        self.views = 0
        self.likes = 0
        self.comments = 0
        self.shares = 0
        self.saves = 0
        self.calls: list[str] = []

    async def get_post(self, url: str) -> SocialMediaPost:
        self.calls.append(url)
        return SocialMediaPost(
            external_id=url.rsplit("/", 1)[-1],
            url=url,
            uploaded_at=self.uploaded_at,
            views=self.views,
            likes=self.likes,
            comments=self.comments,
            shares=self.shares,
            saves=self.saves,
        )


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
def fake_social_media() -> FakeSocialMedia:
    return FakeSocialMedia()


@pytest.fixture
def post_service(campaign_service, fake_social_media) -> PostService:
    return PostService(campaign_service, {Platform.TIKTOK: fake_social_media})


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
async def fastapi_client(fake_social_media):
    from api.app import app
    from api.deps import get_post_service

    app.dependency_overrides[get_post_service] = lambda: PostService(
        CampaignService(), {Platform.TIKTOK: fake_social_media}
    )
    try:
        async with LifespanManager(app=app):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as ac:
                yield ac
    finally:
        app.dependency_overrides.pop(get_post_service, None)
