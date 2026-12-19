
from pymongo import ASCENDING, DESCENDING

from app.db.mongodb import get_database


def create_alert_indexes() -> None:
    db = get_database()

    alerts = db["system_alerts"]
    events = db["system_events"]

    # Alert indexes
    alerts.create_index(
        [("alert_id", ASCENDING)],
        unique=True,
    )

    alerts.create_index(
        [("status", ASCENDING), ("created_at", DESCENDING)],
    )

    alerts.create_index(
        [("category", ASCENDING), ("severity", ASCENDING)],
    )

    alerts.create_index(
        [
            ("source", ASCENDING),
            ("category", ASCENDING),
            ("status", ASCENDING),
        ],
    )

    # System event indexes
    events.create_index(
        [("created_at", DESCENDING)],
    )

    events.create_index(
        [("category", ASCENDING), ("created_at", DESCENDING)],
    )

    print("LUFFY BOX alert indexes created successfully")
