
from datetime import datetime, timezone
from typing import Any

from pymongo import ReturnDocument

from app.core.monitor_config import monitoring_config
from app.db.mongodb import get_database
from app.models.alert import (
    AlertCategory,
    AlertCreate,
    AlertSeverity,
)
from app.services.alert_service import (
    create_or_update_alert,
    resolve_alert,
)
from app.services.event_service import record_system_event
from app.services.storage_service import (
    get_physical_disks,
    get_smart_report,
)


def _update_monitoring_state(
    key: str,
    new_state: str,
) -> bool:
    """
    Persist monitoring state and return True when it changes.
    """

    db = get_database()
    now = datetime.now(timezone.utc)

    previous = db["system_settings"].find_one_and_update(
        {"_id": f"monitoring_state:{key}"},
        {
            "$set": {
                "value": new_state,
                "updated_at": now,
            }
        },
        upsert=True,
        return_document=ReturnDocument.BEFORE,
    )

    return previous is None or previous.get("value") != new_state


def _record_transition(
    key: str,
    new_state: str,
    category: str,
    event_type: str,
    title: str,
    message: str,
    source: str,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Record an event only when a monitored state changes."""

    changed = _update_monitoring_state(key, new_state)

    if changed:
        record_system_event(
            category=category,
            event_type=event_type,
            title=title,
            message=message,
            source=source,
            metadata=metadata,
        )


def _evaluate_alert(
    category: AlertCategory,
    source: str,
    severity: AlertSeverity | None,
    title: str,
    message: str,
) -> None:
    """Create/update an alert or resolve it when the condition clears."""

    if severity is None:
        resolve_alert(source, category.value)
        return

    create_or_update_alert(
        AlertCreate(
            category=category,
            severity=severity,
            title=title,
            message=message,
            source=source,
        )
    )


def _check_temperature(temperature: int) -> None:
    config = monitoring_config

    if temperature >= config.temperature_critical:
        severity = AlertSeverity.CRITICAL
        state = "critical"
        title = "HDD Temperature Critical"

    elif temperature >= config.temperature_warning:
        severity = AlertSeverity.WARNING
        state = "warning"
        title = "HDD Temperature Warning"

    else:
        severity = None
        state = "normal"
        title = "HDD Temperature Normal"

    _evaluate_alert(
        category=AlertCategory.TEMPERATURE,
        source="disk:sda:temperature",
        severity=severity,
        title=title,
        message=f"HDD temperature is currently {temperature}°C.",
    )

    _record_transition(
        key="temperature",
        new_state=state,
        category="temperature",
        event_type="temperature_state_changed",
        title=title,
        message=f"HDD temperature is {temperature}°C.",
        source="disk:sda:temperature",
        metadata={"temperature_celsius": temperature},
    )


def _check_smart(smart: dict[str, Any]) -> None:
    health = (smart.get("health_status") or "UNKNOWN").upper()
    attributes = smart.get("attributes") or {}

    # SMART overall health
    if health == "FAILED":
        health_severity = AlertSeverity.CRITICAL
        health_state = "failed"

    elif health == "PASSED":
        health_severity = None
        health_state = "passed"

    else:
        # An unknown result is not proof of disk failure.
        health_severity = AlertSeverity.WARNING
        health_state = "unknown"

    _evaluate_alert(
        category=AlertCategory.DISK_HEALTH,
        source="disk:sda:smart_health",
        severity=health_severity,
        title="HDD SMART Health Warning",
        message=f"HDD SMART health status: {health}.",
    )

    _record_transition(
        key="smart_health",
        new_state=health_state,
        category="disk_health",
        event_type="smart_health_changed",
        title="HDD SMART Health Changed",
        message=f"HDD SMART health status is {health}.",
        source="disk:sda:smart_health",
        metadata={"health_status": health},
    )

    # SMART sector counters
    sector_checks = [
        (
            "reallocated_sectors",
            "Reallocated Sectors Detected",
        ),
        (
            "pending_sectors",
            "Pending Sectors Detected",
        ),
        (
            "offline_uncorrectable",
            "Offline Uncorrectable Sectors Detected",
        ),
    ]

    for attribute, title in sector_checks:
        value = attributes.get(attribute)

        # Missing SMART attributes must not be treated as zero.
        if value is None:
            continue

        severity = (
            AlertSeverity.WARNING if value > 0 else None
        )

        _evaluate_alert(
            category=AlertCategory.DISK_HEALTH,
            source=f"disk:sda:{attribute}",
            severity=severity,
            title=(
                title if value > 0
                else f"{attribute.replace('_', ' ').title()} Normal"
            ),
            message=(
                f"{attribute.replace('_', ' ').title()}: {value}."
            ),
        )

        _record_transition(
            key=attribute,
            new_state="detected" if value > 0 else "normal",
            category="disk_health",
            event_type="smart_attribute_changed",
            title=(
                title if value > 0
                else f"{attribute.replace('_', ' ').title()} Normal"
            ),
            message=(
                f"{attribute.replace('_', ' ').title()}: {value}."
            ),
            source=f"disk:sda:{attribute}",
            metadata={"attribute": attribute, "value": value},
        )


def _check_storage(storage: dict[str, Any]) -> None:
    usage = storage.get("usage_percent")

    if usage is None:
        return

    config = monitoring_config

    if usage >= config.storage_critical_percent:
        severity = AlertSeverity.CRITICAL
        state = "critical"
        title = "Storage Almost Full"

    elif usage >= config.storage_warning_percent:
        severity = AlertSeverity.WARNING
        state = "warning"
        title = "Storage Usage High"

    else:
        severity = None
        state = "normal"
        title = "Storage Usage Normal"

    _evaluate_alert(
        category=AlertCategory.STORAGE,
        source="disk:sda:storage_usage",
        severity=severity,
        title=title,
        message=f"Storage usage is currently {usage:.2f}%.",
    )

    _record_transition(
        key="storage_usage",
        new_state=state,
        category="storage",
        event_type="storage_usage_state_changed",
        title=title,
        message=f"Storage usage is {usage:.2f}%.",
        source="disk:sda:storage_usage",
        metadata={"usage_percent": usage},
    )


def run_monitoring_cycle() -> dict[str, Any]:
    """
    Run one read-only monitoring cycle.

    Disk discovery, SMART querying and alert processing
    are deliberately handled as separate operations.
    """

    # Step 1: Discover the configured physical disk.
    try:
        storage_data = get_physical_disks()

    except Exception as error:
        _record_transition(
            key="disk_discovery",
            new_state="error",
            category="system",
            event_type="disk_discovery_failed",
            title="Disk Discovery Failed",
            message=str(error),
            source="system:disk_discovery",
        )

        return {
            "status": "error",
            "stage": "disk_discovery",
            "message": str(error),
        }

    disks = storage_data.get("disks", [])

    # Step 2: Check physical disk availability.
    if not disks:
        _evaluate_alert(
            category=AlertCategory.STORAGE,
            source="disk:sda:connection",
            severity=AlertSeverity.CRITICAL,
            title="PiBOX HDD Disconnected",
            message="The configured PiBOX HDD was not detected.",
        )

        _record_transition(
            key="disk_connection",
            new_state="disconnected",
            category="storage",
            event_type="disk_disconnected",
            title="PiBOX HDD Disconnected",
            message="The configured PiBOX HDD was not detected.",
            source="disk:sda",
        )

        return {
            "status": "disconnected",
            "disk_count": 0,
        }

    _evaluate_alert(
        category=AlertCategory.STORAGE,
        source="disk:sda:connection",
        severity=None,
        title="PiBOX HDD Connected",
        message="The configured PiBOX HDD is available.",
    )

    _record_transition(
        key="disk_connection",
        new_state="connected",
        category="storage",
        event_type="disk_connected",
        title="PiBOX HDD Connected",
        message="The configured PiBOX HDD is available.",
        source="disk:sda",
        metadata={"disk_count": len(disks)},
    )

    # Step 3: Check filesystem usage.
    _check_storage(storage_data.get("filesystem_usage") or {})

    # Step 4: Read SMART separately.
    try:
        smart = get_smart_report()

    except Exception as error:
        _evaluate_alert(
            category=AlertCategory.SYSTEM,
            source="disk:sda:smart_monitoring",
            severity=AlertSeverity.WARNING,
            title="SMART Monitoring Unavailable",
            message=f"Unable to retrieve HDD SMART data: {error}",
        )

        _record_transition(
            key="smart_monitoring",
            new_state="error",
            category="system",
            event_type="smart_monitoring_failed",
            title="SMART Monitoring Failed",
            message=str(error),
            source="disk:sda:smart_monitoring",
        )

        return {
            "status": "partial",
            "disk_count": len(disks),
            "smart_status": "unavailable",
            "message": str(error),
        }

    _evaluate_alert(
        category=AlertCategory.SYSTEM,
        source="disk:sda:smart_monitoring",
        severity=None,
        title="SMART Monitoring Restored",
        message="HDD SMART monitoring is working again.",
    )

    _record_transition(
        key="smart_monitoring",
        new_state="available",
        category="system",
        event_type="smart_monitoring_restored",
        title="SMART Monitoring Restored",
        message="HDD SMART monitoring is working again.",
        source="disk:sda:smart_monitoring",
    )

    # Step 5: Evaluate SMART results.
    _check_smart(smart)

    # Step 6: Evaluate temperature.
    temperature = smart.get("temperature_celsius")

    if temperature is not None:
        _check_temperature(temperature)

    return {
        "status": "healthy",
        "disk_count": len(disks),
        "temperature_celsius": temperature,
        "smart_health": smart.get("health_status"),
        "storage_usage_percent": (
            storage_data.get("filesystem_usage") or {}
        ).get("usage_percent"),
    }
