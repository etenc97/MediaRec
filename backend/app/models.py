"""Pydantic models for API request/response."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

Domain = Literal["games", "movies", "tv"]
RecommendMode = Literal["popular", "hidden_gems"]


class Item(BaseModel):
    """A single media item (game, movie, or TV show)."""

    id: str
    title: str
    domain: Domain
    genres: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    description: str = ""
    reason: Optional[str] = None


class DomainInfo(BaseModel):
    """Metadata for a domain."""

    id: Domain
    label: str


class LikeRequest(BaseModel):
    """Request body for liking an item."""

    item_id: str
    domain: Domain


class RecommendRequest(BaseModel):
    """Request body for getting recommendations."""

    domain: Domain
    liked_item_ids: list[str] = Field(default_factory=list, alias="likedItemIds")
    k: int = Field(default=10, ge=1, le=500)
    mode: RecommendMode = "popular"

    model_config = {"populate_by_name": True}
