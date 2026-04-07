"""TF-IDF + cosine similarity recommendation engine."""
from __future__ import annotations

import re

import logging
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.data.normalize import PROCESSED_ITEMS_PATH, SCHEMA_COLUMNS

logger = logging.getLogger(__name__)


def _safe_str(s: object) -> str:
    """Coerce value to non-null string for text features."""
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return ""
    return str(s).strip()


def _metadata_field_to_text(value: object) -> str:
    """Normalize genres/tags/description cells to a single string; missing → empty.

    Pipe- or comma-separated strings from CSV pass through ``_safe_str``; list/tuple/ndarray
    values are joined with spaces.
    """
    if value is None or value is pd.NA:
        return ""
    if isinstance(value, (list, tuple)):
        return " ".join(p for p in (_safe_str(x) for x in value) if p)
    if isinstance(value, np.ndarray):
        if value.size == 0:
            return ""
        if value.ndim == 0:
            return _metadata_field_to_text(value.item())
        return _metadata_field_to_text(value.tolist())
    return _safe_str(value)


def _build_text_column(df: pd.DataFrame) -> pd.Series:
    """Build TF-IDF input text with field repetition weights.

    We repeat genres ×3, tags ×4, and description ×1 so TF-IDF up-weights structured
    metadata (genres/tags) over long, noisy plot or marketing text in ``description``.
    """
    idx = df.index
    empty = pd.Series("", index=idx, dtype=object)
    genres = df.get("genres", empty).reindex(idx)
    tags = df.get("tags", empty).reindex(idx)
    desc = df.get("description", empty).reindex(idx)
    genres = genres.where(genres.notna(), "")
    tags = tags.where(tags.notna(), "")
    desc = desc.where(desc.notna(), "")

    def combine_row(g: object, t: object, d: object) -> str:
        g_s = _metadata_field_to_text(g)
        t_s = _metadata_field_to_text(t)
        d_s = _metadata_field_to_text(d)
        chunks: list[str] = []
        # Stronger metadata (genres/tags) vs. noisy plot text: repetition boosts TF-IDF signal from tags/genres.
        if g_s:
            chunks.append(((g_s + " ") * 3).rstrip())
        if t_s:
            chunks.append(((t_s + " ") * 4).rstrip())
        if d_s:
            chunks.append(((d_s + " ") * 1).rstrip())
        return " ".join(c for c in chunks if c) if chunks else ""

    combined = [combine_row(g, t, d) for g, t, d in zip(genres, tags, desc)]
    return pd.Series(combined, index=idx, dtype=object)


def _normalize_popularity(pop: np.ndarray) -> np.ndarray:
    """Min-max normalize popularity to [0, 1] within the domain; NaN treated as 0."""
    x = np.asarray(pop, dtype=float)
    x = np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)
    mn = float(np.min(x))
    mx = float(np.max(x))
    if mx <= mn:
        return np.zeros_like(x, dtype=float)
    return (x - mn) / (mx - mn)


def _token_set(text: object) -> set[str]:
    """Split a genres/tags string into a set of tokens."""
    if text is None or (isinstance(text, float) and np.isnan(text)):
        return set()
    s = str(text).strip()
    if not s:
        return set()
    parts = re.split(r"[|,]", s)
    return {p.strip() for p in parts if p.strip()}


class RecommenderEngine:
    """Content-based recommender using TF-IDF and cosine similarity."""

    def __init__(self, items_path: Path | None = None) -> None:
        if items_path is None:
            items_path = PROCESSED_ITEMS_PATH
        self._path = Path(items_path)

        if not self._path.exists():
            logger.warning("Items CSV not found at %s; engine will return empty results", self._path)
            self._df = pd.DataFrame(columns=SCHEMA_COLUMNS)
            self._vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            self._tfidf_matrix = np.zeros((0, 0))
            return

        try:
            self._df = pd.read_csv(self._path)
        except Exception:
            logger.exception("Failed to load items from %s", self._path)
            self._df = pd.DataFrame(columns=SCHEMA_COLUMNS)
            self._vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            self._tfidf_matrix = np.zeros((0, 0))
            return

        for col in SCHEMA_COLUMNS:
            if col not in self._df.columns:
                self._df[col] = pd.NA

        text = _build_text_column(self._df).str.strip()
        # Placeholder for empty docs so TfidfVectorizer keeps the row
        text = text.where(text != "", "no_text")

        self._vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self._tfidf_matrix = self._vectorizer.fit_transform(text.astype(str))

    def recommend(
        self,
        domain: str,
        liked_item_ids: list[str],
        k: int = 10,
        mode: str = "popular",
    ) -> list[dict]:
        """
        Return top-k recommendations for the given domain.

        - If liked_item_ids is empty, returns top items by popularity.
        - Otherwise, builds a user profile (mean of liked items' TF-IDF vectors),
          ranks by mode: ``popular`` blends similarity with popularity; ``hidden_gems``
          favors similarity while down-weighting very popular items.
        """
        mask = self._df["domain"].astype(str) == domain
        df_domain = self._df.loc[mask].copy()
        if df_domain.empty:
            return []

        n = len(df_domain)
        k = min(k, n)

        if not liked_item_ids:
            # Top by popularity (NaN last)
            pop = df_domain["popularity"].astype(float)
            pop = pop.fillna(-np.inf)
            top_idx = pop.nlargest(k).index
            out = df_domain.loc[top_idx]
            records: list[dict] = []
            for _, row in out.iterrows():
                rec = row.to_dict()
                rec["reason"] = f"Popular in {domain}"
                records.append(rec)
            return records

        # Indices of domain rows in the full dataframe
        domain_iloc = np.where(mask)[0]
        item_id_to_iloc = {str(self._df.loc[i, "item_id"]): i for i in domain_iloc}

        liked_set = set(liked_item_ids)
        liked_ilocs = [item_id_to_iloc[id_] for id_ in liked_item_ids if id_ in item_id_to_iloc]
        if not liked_ilocs:
            # Liked IDs not in dataset; fallback to popularity
            pop = df_domain["popularity"].astype(float)
            pop = pop.fillna(-np.inf)
            top_idx = pop.nlargest(k).index
            out = df_domain.loc[top_idx]
            records: list[dict] = []
            for _, row in out.iterrows():
                rec = row.to_dict()
                rec["reason"] = f"Popular in {domain}"
                records.append(rec)
            return records

        # User profile: mean of liked items' TF-IDF vectors
        liked_vectors = self._tfidf_matrix[liked_ilocs]
        liked_dense = liked_vectors.toarray()
        user_profile = np.mean(liked_dense, axis=0, keepdims=True)

        # Per-liked-item similarities for explanations
        # Shape: (n_liked, n_domain)
        domain_iloc = np.where(mask)[0]
        domain_matrix = self._tfidf_matrix[domain_iloc]
        sim_liked_domain = cosine_similarity(liked_vectors, domain_matrix)

        # Cosine similarity between user profile and all domain items
        sims = cosine_similarity(user_profile, domain_matrix).ravel().astype(float)

        domain_item_ids = df_domain["item_id"].astype(str).values
        liked_mask = np.array([id_ in liked_set for id_ in domain_item_ids], dtype=bool)

        pop = df_domain["popularity"].to_numpy(dtype=float)
        pop_norm = _normalize_popularity(pop)

        if mode == "hidden_gems":
            sims_pos = np.clip(sims, 0.0, 1.0)
            # Penalize very popular items so less popular but relevant titles surface
            scores = sims_pos * (1.0 - 0.55 * pop_norm)
        else:
            # popular (default): combine similarity with popularity
            sims_pos = np.clip(sims, 0.0, 1.0)
            scores = 0.6 * sims_pos + 0.4 * pop_norm

        scores[liked_mask] = -np.inf

        # Top k by score
        top_positions = np.argsort(-scores)[:k]

        # Metadata for explanations
        liked_df = self._df.loc[liked_ilocs]
        liked_titles = liked_df["title"].fillna("").astype(str).tolist()
        liked_genres_raw = liked_df["genres"].fillna("").astype(str).tolist()

        records: list[dict] = []
        for pos in top_positions:
            row = df_domain.iloc[pos]
            # Find liked item with highest similarity for this recommendation
            best_idx = int(np.argmax(sim_liked_domain[:, pos]))
            liked_title = liked_titles[best_idx] if liked_titles else ""

            rec_genres = _token_set(row.get("genres"))
            liked_genres = _token_set(liked_genres_raw[best_idx] if liked_genres_raw else "")
            shared = sorted(rec_genres & liked_genres)

            if shared:
                reason = f"Similar to {liked_title} (shared genres: {', '.join(shared[:3])})"
            else:
                reason = f"Recommended because you liked {liked_title}"

            rec = row.to_dict()
            rec["reason"] = reason
            records.append(rec)

        return records
