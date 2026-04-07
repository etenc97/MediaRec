"""Recommendations endpoint using RecommenderEngine."""
import logging

from fastapi import APIRouter, Depends, Request

from app.models import Item, RecommendRequest
from app.recommender.engine import RecommenderEngine

router = APIRouter()
logger = logging.getLogger(__name__)


def get_recommender(request: Request) -> RecommenderEngine:
    return request.app.state.recommender


def _row_to_item(row: dict) -> Item:
    """Convert unified row dict to Item model."""
    genres_raw = row.get("genres") or ""
    tags_raw = row.get("tags") or ""
    genres = [g for g in str(genres_raw).split("|") if g]
    tags = [t for t in str(tags_raw).split("|") if t]

    return Item(
        id=str(row.get("item_id") or ""),
        title=str(row.get("title") or ""),
        domain=row.get("domain"),
        genres=genres,
        tags=tags,
        description=str(row.get("description") or ""),
        reason=row.get("reason"),
    )


@router.post("", response_model=list[Item])
def recommend(
    body: RecommendRequest,
    recommender: RecommenderEngine = Depends(get_recommender),
):
    """Get recommendations for a domain (TF-IDF + cosine similarity; fallback to popularity)."""
    logger.info("liked_item_ids=%s", body.liked_item_ids)
    rows = recommender.recommend(
        domain=body.domain,
        liked_item_ids=body.liked_item_ids,
        k=body.k,
        mode=body.mode,
    )
    if rows:
        logger.debug("Recommend sample keys: %s", list(rows[0].keys()))
    return [_row_to_item(row) for row in rows]
