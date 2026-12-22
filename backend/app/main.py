import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.db import dispose_engine
from app.core.scheduler import SnapshotScheduler
from app.modules.admin.router import router as admin_router
from app.modules.admin.ui import router as admin_ui_router
from app.modules.ai_chat.router import router as ai_chat_router
from app.modules.auth.router import router as auth_router
from app.modules.billing.router import router as billing_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.embed.router import router as embed_router
from app.modules.history.cleanup import CLEANUP_INTERVAL_SECONDS, clean_up_history
from app.modules.history.router import router as history_router
from app.modules.regional_aurora.router import router as regional_aurora_router
from app.scheduler_job import run_tick

logging.basicConfig(level=logging.DEBUG if settings.DEBUG else logging.INFO)
logger = logging.getLogger(__name__)

scheduler = SnapshotScheduler(tick_fn=run_tick, interval_seconds=settings.SNAPSHOT_INTERVAL_SECONDS)
history_scheduler = SnapshotScheduler(tick_fn=clean_up_history, interval_seconds=CLEANUP_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    history_scheduler.start()
    yield
    await history_scheduler.stop()
    await scheduler.stop()
    await dispose_engine()


app = FastAPI(title="Aurora Finder API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.CORS_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard_router)
app.include_router(history_router)
app.include_router(ai_chat_router)
app.include_router(regional_aurora_router)
app.include_router(auth_router)
app.include_router(billing_router)
app.include_router(embed_router)
app.include_router(admin_router)
app.include_router(admin_ui_router)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "service": "aurora-int-api"}
