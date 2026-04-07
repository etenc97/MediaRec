"""MediaRec FastAPI entry point."""
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import CORS_ORIGINS, settings
from app.data.normalize import PROCESSED_ITEMS_PATH, normalize_all
from app.data.store import ItemStore
from app.recommender.engine import RecommenderEngine
from app.routers import domains, health, items, profile, recommend

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown hooks: ensure dataset exists and load ItemStore."""
    items_path = PROCESSED_ITEMS_PATH
    try:
        if not items_path.exists():
            logger.info("Processed items.csv not found; running normalize_all()")
            items_path = normalize_all()
    except Exception:  # pragma: no cover - defensive
        logger.exception("Failed to normalize datasets; starting with empty ItemStore")
        items_path = PROCESSED_ITEMS_PATH

    app.state.item_store = ItemStore(items_path=items_path)
    app.state.recommender = RecommenderEngine(items_path=items_path)
    yield


app = FastAPI(
    title=settings.app_name,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Mount routers
app.include_router(health.router, tags=["health"])
app.include_router(domains.router, prefix="/domains", tags=["domains"])
app.include_router(items.router, prefix="/items", tags=["items"])
app.include_router(profile.router, prefix="/profile", tags=["profile"])
app.include_router(recommend.router, prefix="/recommend", tags=["recommend"])
