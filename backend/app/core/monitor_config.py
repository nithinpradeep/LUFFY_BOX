
from dataclasses import dataclass


@dataclass(frozen=True)
class MonitoringConfig:
    # Monitoring frequency
    interval_seconds: int = 60

    # HDD temperature thresholds
    temperature_warning: int = 45
    temperature_critical: int = 55

    # SMART sector thresholds
    reallocated_sectors_warning: int = 0
    pending_sectors_warning: int = 0
    offline_uncorrectable_warning: int = 0

    # Filesystem usage thresholds
    storage_warning_percent: float = 80.0
    storage_critical_percent: float = 90.0


monitoring_config = MonitoringConfig()
