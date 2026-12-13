from sqlalchemy.ext.asyncio import create_async_engine

from config import DATABASE_URL

DB_ENGINE = create_async_engine(DATABASE_URL)
