
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertStatus(str, Enum):
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class AlertCategory(str, Enum):
    STORAGE = "storage"
    DISK_HEALTH = "disk_health"
    TEMPERATURE = "temperature"
    SYSTEM = "system"


class AlertCreate(BaseModel):
    category: AlertCategory
    severity: AlertSeverity
    title: str = Field(min_length=1, max_length=150)
    message: str = Field(min_length=1, max_length=1000)
    source: str = "system"


class AlertDocument(AlertCreate):
    alert_id: str = Field(default_factory=lambda: str(uuid4()))
    status: AlertStatus = AlertStatus.ACTIVE
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    acknowledged_at: datetime | None = None
    resolved_at: datetime | None = None
