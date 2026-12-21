
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pymongo import DESCENDING

from app.db.mongodb import get_database


def record_system_event(
    category: str,
    event_type: str,
    title: str,
    message: str,
    source: str = "system",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Record a system event in MongoDB."""

    db = get_database()

    event = {
        "event_id": str(uuid4()),
        "category": category,
        "event_type": event_type,
        "title": title,
        "message": message,
        "source": source,
        "metadata": metadata or {},
        "created_at": datetime.now(timezone.utc),
    }

    db["system_events"].insert_one(event)

    return event


def _serialize_event(event: dict[str, Any]) -> dict[str, Any]:
    """Convert MongoDB event document into API-friendly data."""

    event["_id"] = str(event["_id"])

    created_at = event.get("created_at")

    if created_at is not None and created_at.tzinfo is None:
        event["created_at"] = created_at.replace(
            tzinfo=timezone.utc
        )

    return event


def get_system_events(
    category: str | None = None,
    event_type: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Retrieve system events with optional filters."""

    db = get_database()

    query: dict[str, Any] = {}

    if category:
        query["category"] = category

    if event_type:
        query["event_type"] = event_type

    results = (
        db["system_events"]
        .find(query)
        .sort("created_at", DESCENDING)
        .limit(limit)
    )

    return [
        _serialize_event(event)
        for event in results
    ]
