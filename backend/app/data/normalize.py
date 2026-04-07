"""Dataset ingestion and normalization for MediaRec.

Creates a unified items table at data/processed/items.csv with schema:
- item_id
- domain
- title
- year
- genres
- tags
- description
- popularity
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


# Paths
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
PROCESSED_ITEMS_PATH = PROCESSED_DIR / "items.csv"

SCHEMA_COLUMNS = [
    "item_id",
    "domain",
    "title",
    "year",
    "genres",
    "tags",
    "description",
    "popularity",
]


def _ensure_processed_dir() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def _extract_title_year(title: str) -> tuple[str, int | None]:
    """Extract (clean_title, year) from MovieLens title like 'Toy Story (1995)'."""
    if not isinstance(title, str):
        return "", None
    match = re.search(r"\((\d{4})\)\s*$", title)
    if not match:
        return title, None
    year_str = match.group(1)
    try:
        year = int(year_str)
    except ValueError:
        return title, None
    clean = title[: match.start()].strip() or title
    return clean, year


def _safe_read_csv(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    try:
        return pd.read_csv(path)
    except Exception:  # pragma: no cover - defensive
        logger.exception("Failed to read CSV at %s", path)
        return None


def _normalize_token_column(series: pd.Series) -> pd.Series:
    """Normalize a free-text genres/tags column to a '|' separated token string.

    Splits on common delimiters (',' and '|'), trims whitespace, drops duplicates
    while preserving order. Returns pandas string dtype with NA for empty values.
    """
    if series is None:
        return pd.Series([], dtype="string")

    def process(value: object) -> object:
        if pd.isna(value):
            return pd.NA
        text = str(value).strip()
        if not text:
            return pd.NA
        tokens = re.split(r"[|,]", text)
        tokens = [t.strip() for t in tokens if t.strip()]
        if not tokens:
            return pd.NA
        # De-duplicate while preserving order
        seen = {}
        for t in tokens:
            if t not in seen:
                seen[t] = True
        return "|".join(seen.keys())

    return series.map(process).astype("string")


def _normalize_movies() -> pd.DataFrame:
    """Normalize MovieLens movies + tags + ratings to unified schema."""
    movies_path = RAW_DIR / "movielens" / "movies.csv"
    tags_path = RAW_DIR / "movielens" / "tags.csv"
    ratings_path = RAW_DIR / "movielens" / "ratings.csv"

    movies = _safe_read_csv(movies_path)
    if movies is None or movies.empty or "movieId" not in movies.columns:
        logger.info("MovieLens movies.csv missing or empty at %s; skipping movies domain", movies_path)
        return pd.DataFrame(columns=SCHEMA_COLUMNS)

    # Aggregate tags per movie
    tags_agg = None
    tags_df = _safe_read_csv(tags_path)
    if tags_df is not None and not tags_df.empty and {"movieId", "tag"} <= set(tags_df.columns):
        tags_agg = (
            tags_df.dropna(subset=["tag"])
            .groupby("movieId")["tag"]
            .apply(lambda s: "|".join(sorted({str(v).strip() for v in s if str(v).strip()})))
        )

    # Popularity as rating count
    popularity = None
    ratings_df = _safe_read_csv(ratings_path)
    if ratings_df is not None and not ratings_df.empty and "movieId" in ratings_df.columns:
        popularity = ratings_df.groupby("movieId")["rating"].count()

    # Extract clean title + year
    titles: list[str] = []
    years: list[int | None] = []
    for raw_title in movies.get("title", []):
        clean, year = _extract_title_year(str(raw_title) if pd.notna(raw_title) else "")
        titles.append(clean)
        years.append(year)

    item_ids = "movies:" + movies["movieId"].astype(str)

    genres = _normalize_token_column(movies.get("genres"))

    df = pd.DataFrame(
        {
            "item_id": item_ids,
            "domain": "movies",
            "title": titles,
            "year": years,
            "genres": genres,
        }
    )

    if tags_agg is not None:
        df["tags"] = movies["movieId"].map(tags_agg).astype("string")
    else:
        df["tags"] = pd.Series([pd.NA] * len(df), dtype="string")

    if popularity is not None:
        df["popularity"] = movies["movieId"].map(popularity).astype("float")
    else:
        df["popularity"] = pd.Series([pd.NA] * len(df), dtype="float")

    df["description"] = pd.Series([pd.NA] * len(df), dtype="string")

    df = df.reindex(columns=SCHEMA_COLUMNS)
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    return df


def _find_first_column(df: pd.DataFrame, candidates: Iterable[str]) -> str | None:
    for name in candidates:
        if name in df.columns:
            return name
    return None


def _normalize_games() -> pd.DataFrame:
    """Normalize games.csv to unified schema using explicit mappings."""
    games_path = RAW_DIR / "games" / "games.csv"
    df_raw = _safe_read_csv(games_path)
    if df_raw is None or df_raw.empty:
        logger.info("Games dataset missing or empty at %s; skipping games domain", games_path)
        return pd.DataFrame(columns=SCHEMA_COLUMNS)

    # Explicit column mappings
    if "appid" not in df_raw.columns or "name" not in df_raw.columns:
        logger.warning("Games CSV missing required columns appid/name at %s; skipping", games_path)
        return pd.DataFrame(columns=SCHEMA_COLUMNS)

    ids = df_raw["appid"].astype(str)
    titles = df_raw["name"].astype("string")

    # Year from release_date if present
    if "release_date" in df_raw.columns:
        years = pd.to_datetime(df_raw["release_date"], errors="coerce").dt.year.astype("Int64")
    else:
        years = pd.Series([pd.NA] * len(df_raw), dtype="Int64")

    genres = _normalize_token_column(df_raw.get("genres"))
    tags = _normalize_token_column(df_raw.get("steamspy_tags"))
    description = df_raw.get("categories", pd.Series([pd.NA] * len(df_raw), dtype="string")).astype(
        "string"
    )

    if "positive_ratings" in df_raw.columns:
        popularity = pd.to_numeric(df_raw["positive_ratings"], errors="coerce")
    else:
        popularity = pd.Series(np.nan, index=df_raw.index, dtype="float")

    df = pd.DataFrame(
        {
            "item_id": "games:" + ids,
            "domain": "games",
            "title": titles,
            "year": years,
            "genres": genres,
            "tags": tags,
            "description": description,
            "popularity": popularity,
        }
    )
    df = df.reindex(columns=SCHEMA_COLUMNS)
    return df


def _normalize_tv() -> pd.DataFrame:
    """Normalize tv.csv to unified schema using explicit mappings."""
    tv_path = RAW_DIR / "tv" / "tv.csv"
    df_raw = _safe_read_csv(tv_path)
    if df_raw is None or df_raw.empty:
        logger.info("TV dataset missing or empty at %s; skipping tv domain", tv_path)
        return pd.DataFrame(columns=SCHEMA_COLUMNS)

    if "show_id" not in df_raw.columns or "title" not in df_raw.columns:
        logger.warning("TV CSV missing required columns show_id/title at %s; skipping", tv_path)
        return pd.DataFrame(columns=SCHEMA_COLUMNS)

    ids = df_raw["show_id"].astype(str)
    titles = df_raw["title"].astype("string")

    if "release_year" in df_raw.columns:
        years = pd.to_numeric(df_raw["release_year"], errors="coerce").astype("Int64")
    else:
        years = pd.Series([pd.NA] * len(df_raw), dtype="Int64")

    listed_in = df_raw.get("listed_in")
    genres = _normalize_token_column(listed_in)
    tags = _normalize_token_column(listed_in)

    description = df_raw.get(
        "description", pd.Series([pd.NA] * len(df_raw), dtype="string")
    ).astype("string")

    popularity = pd.Series(np.nan, index=df_raw.index, dtype="float")

    df = pd.DataFrame(
        {
            "item_id": "tv:" + ids,
            "domain": "tv",
            "title": titles,
            "year": years,
            "genres": genres,
            "tags": tags,
            "description": description,
            "popularity": popularity,
        }
    )
    df = df.reindex(columns=SCHEMA_COLUMNS)
    return df


def normalize_all() -> Path:
    """Normalize all known datasets into a single CSV.

    Returns the path to the generated items.csv.
    Safely skips missing datasets.
    """
    _ensure_processed_dir()

    # Normalize each domain separately so we can report row counts.
    try:
        movies_df = _normalize_movies()
    except Exception:  # pragma: no cover - defensive
        logger.exception("Failed to normalize movies dataset; skipping")
        movies_df = pd.DataFrame(columns=SCHEMA_COLUMNS)

    try:
        games_df = _normalize_games()
    except Exception:  # pragma: no cover - defensive
        logger.exception("Failed to normalize games dataset; skipping")
        games_df = pd.DataFrame(columns=SCHEMA_COLUMNS)

    try:
        tv_df = _normalize_tv()
    except Exception:  # pragma: no cover - defensive
        logger.exception("Failed to normalize tv dataset; skipping")
        tv_df = pd.DataFrame(columns=SCHEMA_COLUMNS)

    frames = [df for df in (movies_df, games_df, tv_df) if not df.empty]
    if frames:
        all_items = pd.concat(frames, ignore_index=True)
    else:
        all_items = pd.DataFrame(columns=SCHEMA_COLUMNS)

    # Print and log summary
    movies_count = len(movies_df)
    games_count = len(games_df)
    tv_count = len(tv_df)
    total_count = len(all_items)

    summary = (
        f"Movies rows: {movies_count}\n"
        f"Games rows: {games_count}\n"
        f"TV rows: {tv_count}\n"
        f"Total rows: {total_count}"
    )

    print(summary)
    print(summary.replace("\n", " | "))

    all_items.to_csv(PROCESSED_ITEMS_PATH, index=False)
    logger.info("Wrote %d items to %s", len(all_items), PROCESSED_ITEMS_PATH)
    return PROCESSED_ITEMS_PATH


__all__ = ["normalize_all", "PROCESSED_ITEMS_PATH", "SCHEMA_COLUMNS"]

