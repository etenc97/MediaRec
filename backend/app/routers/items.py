"""Items search endpoint backed by ItemStore."""
from fastapi import APIRouter, Depends, Query, Request

from app.data.store import ItemStore
from app.models import Domain, Item

router = APIRouter()


def get_item_store(request: Request) -> ItemStore:
    return request.app.state.item_store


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
    )


@router.get("/search", response_model=list[Item])
def search_items(
    domain: Domain = Query(..., description="Domain to search in"),
    q: str = Query("", description="Search query"),
    store: ItemStore = Depends(get_item_store),
):
    """Search items in a domain using ItemStore (case-insensitive over title/genres/tags)."""
    rows = store.search(domain, q)
    return [_row_to_item(row) for row in rows]
