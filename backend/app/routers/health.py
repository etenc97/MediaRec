"""Health check endpoint."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health():
    """Health check for load balancers / monitoring."""
    return {"status": "ok", "service": "mediarec"}
