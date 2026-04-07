"""Content-based recommender stub (TF-IDF over genres/tags/text + cosine similarity)."""
# Placeholder: will implement TF-IDF vectorization and cosine similarity.
# Fallback to popularity when no user preferences or cold start.


def recommend_content_based(
    domain: str,
    liked_item_ids: list[str],
    candidate_items: list[dict],
    top_k: int = 10,
) -> list[dict]:
    """Return top_k recommendations. Stub: returns empty list."""
    return []
