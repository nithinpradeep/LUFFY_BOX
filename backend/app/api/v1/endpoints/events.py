
from fastapi import APIRouter, Query

from app.services.event_service import get_system_events


router = APIRouter()


@router.get("/events")
async def list_system_events(
    category: str | None = None,
    event_type: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
):
    events = get_system_events(
        category=category,
        event_type=event_type,
        limit=limit,
    )

    return {
        "count": len(events),
        "events": events,
    }
