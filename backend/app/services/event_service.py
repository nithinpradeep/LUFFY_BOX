
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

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
