import logging

from fastapi import FastAPI

from .config import get_settings
from .database import Base, engine
from .kafka import lifespan
from .routers import databases, schedules, servers, users

logging.basicConfig(level=logging.INFO)

settings = get_settings()

app = FastAPI(
    title="Catalog Service",
    version="1.0.0",
    root_path="",
    lifespan=lifespan,
)


@app.on_event("startup")
async def on_startup() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


app.include_router(servers.router, prefix=settings.api_prefix)
app.include_router(users.router, prefix=settings.api_prefix)
app.include_router(databases.router, prefix=settings.api_prefix)
app.include_router(schedules.router, prefix=settings.api_prefix)


@app.get("/", include_in_schema=False)
async def health() -> dict[str, str]:
    return {
        "service": settings.service_name,
        "docs": "/docs",
        "openapi": "/openapi.json",
    }
