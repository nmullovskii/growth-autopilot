import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import AsyncSessionLocal
from .routers import auth, products, playbooks, playbook_runs, agents, channels, metrics, channel_connections, billing, meta_ads
from .services.seed import seed_playbooks
from .telemetry.otel import setup_telemetry

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_telemetry(settings.otel_exporter_endpoint)
    logger.info("Growth Autopilot API starting up")
    try:
        async with AsyncSessionLocal() as session:
            await seed_playbooks(session)
    except Exception:
        logger.exception("Failed to sync playbook seed during startup")
    yield
    logger.info("Growth Autopilot API shutting down")


app = FastAPI(
    title="Growth Autopilot API",
    version="1.0.0",
    description="Two-sided AI growth platform for EU B2C mobile apps",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://app.growthautopilot.io"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth")
app.include_router(products.router, prefix="/api")
app.include_router(playbooks.router, prefix="/api")
app.include_router(playbook_runs.router, prefix="/api")
app.include_router(agents.router, prefix="/api")
app.include_router(channels.router, prefix="/api")
app.include_router(channel_connections.router, prefix="/api")
app.include_router(meta_ads.router, prefix="/api")
app.include_router(billing.router, prefix="/api")
app.include_router(metrics.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}
