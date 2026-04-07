"""ItemStore backed by the unified items.csv produced by normalize_all()."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable

import pandas as pd

from app.data.normalize import PROCESSED_ITEMS_PATH, SCHEMA_COLUMNS

logger = logging.getLogger(__name__)


class ItemStore:
  """In-memory store for unified media items."""

  def __init__(self, items_path: Path | None = None) -> None:
      if items_path is None:
          items_path = PROCESSED_ITEMS_PATH
      self._path = Path(items_path)

      if self._path.exists():
          try:
              df = pd.read_csv(self._path)
          except Exception:  # pragma: no cover - defensive
              logger.exception("Failed to read items CSV at %s; using empty store", self._path)
              df = pd.DataFrame(columns=SCHEMA_COLUMNS)
      else:
          df = pd.DataFrame(columns=SCHEMA_COLUMNS)

      # Ensure required columns exist
      for col in SCHEMA_COLUMNS:
          if col not in df.columns:
              df[col] = pd.NA

      # Simple search text column (lowercased title + genres + tags)
      df["_search_text"] = (
          df["title"].fillna("").astype(str)
          + " "
          + df["genres"].fillna("").astype(str)
          + " "
          + df["tags"].fillna("").astype(str)
      ).str.lower()

      self._df = df

  # Public API ---------------------------------------------------------------

  def get_domains(self) -> list[str]:
      """Return sorted list of available domains."""
      domains = (
          self._df["domain"]
          .dropna()
          .astype(str)
          .unique()
          .tolist()
      )
      return sorted(d for d in domains if d)

  def search(self, domain: str, q: str) -> list[dict]:
      """Search items within a domain by title/genres/tags (case-insensitive)."""
      df = self._df[self._df["domain"] == domain]
      if df.empty:
          return []

      if not q or not q.strip():
          result = df
      else:
          q_lower = q.lower()
          mask = df["_search_text"].str.contains(q_lower, na=False)
          result = df[mask]

      return result.to_dict(orient="records")

  def get_by_ids(self, domain: str, ids: Iterable[str]) -> list[dict]:
      """Return items for given IDs in the specified domain, preserving ID order."""
      ids_list = list(ids)
      if not ids_list:
          return []

      df = self._df[
          (self._df["domain"] == domain)
          & (self._df["item_id"].astype(str).isin(ids_list))
      ]
      if df.empty:
          return []

      # Preserve order of ids_list
      cat = pd.Categorical(df["item_id"].astype(str), categories=ids_list, ordered=True)
      ordered = df.assign(_order=cat).sort_values("_order")
      return ordered.drop(columns="_order").to_dict(orient="records")


__all__ = ["ItemStore"]

