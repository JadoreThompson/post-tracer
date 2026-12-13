from fastapi import FastAPI

from api.middleware.exception import ExceptionHandlerMiddleware
from campaign.router import router as campaign_router

app = FastAPI(title="Media Manager API")

# Middlewares
app.add_middleware(ExceptionHandlerMiddleware)

# Routers
app.include_router(campaign_router)
