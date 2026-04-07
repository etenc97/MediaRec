"""Domains listing endpoint."""
from fastapi import APIRouter, Depends, Request

from app.data.store import ItemStore
from app.models import DomainInfo

router = APIRouter()


def get_item_store(request: Request) -> ItemStore:
    return request.app.state.item_store


@router.get("", response_model=list[DomainInfo])
def list_domains(store: ItemStore = Depends(get_item_store)):
    """Return available recommendation domains based on loaded data."""
    domain_ids = store.get_domains()
    results: list[DomainInfo] = []
    for d in domain_ids:
        label = {"tv": "TV Shows"}.get(d, d.capitalize())
        results.append(DomainInfo(id=d, label=label))
    return results
