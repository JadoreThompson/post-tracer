import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from api.middleware.exception import ExceptionHandlerMiddleware
from campaign.router import router as campaign_router
from config import (
    ANALYTICS_COLLECTOR_ENABLED,
    ANALYTICS_POLL_INTERVAL_SECONDS,
)
from post.service.analytics import PostAnalyticsCollector
from post.router import router as post_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    collector_task = None
    if ANALYTICS_COLLECTOR_ENABLED:
        collector = PostAnalyticsCollector(
            interval_seconds=ANALYTICS_POLL_INTERVAL_SECONDS
        )
        collector_task = asyncio.create_task(collector.run_periodically())

    try:
        yield
    finally:
        if collector_task is not None:
            collector_task.cancel()
            with suppress(asyncio.CancelledError):
                await collector_task


app = FastAPI(title="Media Manager API", lifespan=lifespan)

# Middlewares
app.add_middleware(ExceptionHandlerMiddleware)

# Routers
app.include_router(campaign_router)
app.include_router(post_router)
