import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from api.middleware.exception import ExceptionHandlerMiddleware
from campaign.router import router as campaign_router
from post.service.analytics.collector import PostAnalyticsCollector
from post.router import router as post_router


app = FastAPI(title="Post Tracer API")

# Middlewares
app.add_middleware(ExceptionHandlerMiddleware)

# Routers
app.include_router(campaign_router)
app.include_router(post_router)
