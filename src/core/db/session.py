from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from core.db.client import DB_ENGINE

smaker = async_sessionmaker(bind=DB_ENGINE, expire_on_commit=False)


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with smaker.begin() as session:
        yield session


async def get_db_session_dep() -> AsyncGenerator[AsyncSession, None]:
    async with get_db_session() as session:
        yield session
