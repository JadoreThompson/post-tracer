from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine

from config import DATABASE_URL

DB_ENGINE = create_async_engine(DATABASE_URL)


@event.listens_for(DB_ENGINE.sync_engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """SQLite only enforces foreign keys when told to, per connection."""
    if DB_ENGINE.dialect.name != "sqlite":
        return

    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()
