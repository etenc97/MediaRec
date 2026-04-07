"""Profile / likes endpoint (stub)."""
from fastapi import APIRouter

from app.models import LikeRequest

router = APIRouter()


@router.post("/like")
def like_item(body: LikeRequest):
    """Record a like for an item. Placeholder: no persistence."""
    return {"ok": True, "item_id": body.item_id, "domain": body.domain}
