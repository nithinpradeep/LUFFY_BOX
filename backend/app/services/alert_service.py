
from datetime import timezone
from typing import Any

from pymongo import DESCENDING, ReturnDocument


from app.db.mongodb import get_database
from app.models.alert import (
    AlertCreate,
    AlertDocument,
    AlertStatus,
    utc_now,
)


def _serialize_alert(alert: dict[str, Any]) -> dict[str, Any]:
    """Convert MongoDB alert document into API-friendly data."""
    alert["_id"] = str(alert["_id"])

    for field in (
        "created_at",
        "updated_at",
        "acknowledged_at",
        "resolved_at",
    ):
        value = alert.get(field)
        if value is not None and value.tzinfo is None:
            alert[field] = value.replace(tzinfo=timezone.utc)

    return alert


def create_or_update_alert(
    alert_data: AlertCreate,
) -> dict[str, Any]:
    """
    Create a new alert or update an existing unresolved alert
    having the same source and category.
    """
    db = get_database()
    alerts = db["system_alerts"]

    now = utc_now()

    existing = alerts.find_one_and_update(
        {
            "source": alert_data.source,
            "category": alert_data.category.value,
            "status": {
                "$in": [
                    AlertStatus.ACTIVE.value,
                    AlertStatus.ACKNOWLEDGED.value,
                ]
            },
        },
        {
            "$set": {
                "severity": alert_data.severity.value,
                "title": alert_data.title,
                "message": alert_data.message,
                "updated_at": now,
            }
        },
        return_document=ReturnDocument.AFTER,
    )

    if existing:
        return _serialize_alert(existing)

    document = AlertDocument(**alert_data.model_dump())

    result = document.model_dump(mode="python")
    result["category"] = document.category.value
    result["severity"] = document.severity.value
    result["status"] = document.status.value

    alerts.insert_one(result)

    return _serialize_alert(result)


def get_alerts(
    status: str | None = None,
    category: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Retrieve alerts with optional filters."""
    db = get_database()

    query: dict[str, Any] = {}

    if status:
        query["status"] = status

    if category:
        query["category"] = category

    results = (
        db["system_alerts"]
        .find(query)
        .sort("created_at", DESCENDING)
        .limit(limit)
    )

    return [_serialize_alert(alert) for alert in results]


def acknowledge_alert(alert_id: str) -> dict[str, Any] | None:
    """Mark an active alert as acknowledged."""
    db = get_database()

    now = utc_now()

    result = db["system_alerts"].find_one_and_update(
        {
            "alert_id": alert_id,
            "status": AlertStatus.ACTIVE.value,
        },
        {
            "$set": {
                "status": AlertStatus.ACKNOWLEDGED.value,
                "acknowledged_at": now,
                "updated_at": now,
            }
        },
        return_document=ReturnDocument.AFTER,
    )

    return _serialize_alert(result) if result else None


def resolve_alert(source: str, category: str) -> int:
    """
    Resolve all active or acknowledged alerts for a
    monitored condition when that condition clears.
    """
    db = get_database()

    now = utc_now()

    result = db["system_alerts"].update_many(
        {
            "source": source,
            "category": category,
            "status": {
                "$in": [
                    AlertStatus.ACTIVE.value,
                    AlertStatus.ACKNOWLEDGED.value,
                ]
            },
        },
        {
            "$set": {
                "status": AlertStatus.RESOLVED.value,
                "resolved_at": now,
                "updated_at": now,
            }
        },
    )

    return result.modified_count


def get_alert_by_id(alert_id: str) -> dict[str, Any] | None:
    """Retrieve one alert by its unique ID."""
    db = get_database()

    result = db["system_alerts"].find_one(
        {"alert_id": alert_id}
    )

    return _serialize_alert(result) if result else None


def resolve_alert_by_id(alert_id: str) -> dict[str, Any] | None:
    """Resolve one active or acknowledged alert."""
    db = get_database()
    now = utc_now()

    result = db["system_alerts"].find_one_and_update(
        {
            "alert_id": alert_id,
            "status": {
                "$in": [
                    AlertStatus.ACTIVE.value,
                    AlertStatus.ACKNOWLEDGED.value,
                ]
            },
        },
        {
            "$set": {
                "status": AlertStatus.RESOLVED.value,
                "resolved_at": now,
                "updated_at": now,
            }
        },
        return_document=ReturnDocument.AFTER,
    )

    return _serialize_alert(result) if result else None