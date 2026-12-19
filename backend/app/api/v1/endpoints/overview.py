
import psutil
from fastapi import APIRouter

from app.services.storage_service import (
    get_physical_disks,
    get_smart_report,
)

router = APIRouter()


@router.get("/overview")
async def get_overview():
    memory = psutil.virtual_memory()

    # Read actual physical storage devices.
    storage_data = get_physical_disks()
    disks = storage_data.get("disks", [])
    filesystem = storage_data.get("filesystem_usage") or {}

    # Read SMART data for the configured PiBOX HDD.
    smart = None
    smart_error = None

    if disks:
        try:
            smart = get_smart_report()
        except Exception as error:
            smart_error = str(error)

    total_capacity_gb = sum(
        disk.get("capacity_gb", 0) or 0
        for disk in disks
    )

    usage_percent = filesystem.get("usage_percent")

    if smart:
        health_status = smart.get("health_status", "UNKNOWN")
        temperature = smart.get("temperature_celsius")
    else:
        health_status = "UNKNOWN"
        temperature = None

    healthy_disks = (
        1 if health_status == "PASSED" else 0
    ) if disks else 0

    return {
        "application": "LUFFY BOX",
        "data_mode": "live_system",

        "system": {
            "cpu_usage": psutil.cpu_percent(interval=0.2),
            "memory": {
                "total_gb": round(
                    memory.total / (1024 ** 3), 2
                ),
                "used_gb": round(
                    memory.used / (1024 ** 3), 2
                ),
                "usage_percent": memory.percent,
            },
        },

        "storage": {
            "total_gb": round(total_capacity_gb, 2),
            "used_gb": filesystem.get("used_gb"),
            "free_gb": filesystem.get("available_gb"),
            "usage_percent": usage_percent,
            "data_source": storage_data.get("data_source"),
        },

        "raid": {
            "status": "NOT_CONFIGURED",
            "level": None,
        },

        "disk_health": {
            "detected": len(disks),
            "healthy": healthy_disks,
            "status": health_status,
            "smart_available": smart is not None,
        },

        "disks": [
            {
                "id": disk["name"],
                "name": disk["device"],
                "model": disk.get("model"),
                "serial": disk.get("serial"),
                "capacity_gb": disk.get("capacity_gb"),
                "interface": disk.get("interface"),
                "temperature": temperature,
                "health": health_status,
                "smart_available": smart is not None,
                "data_source": "live_hardware",
            }
            for disk in disks
        ],

        "smart_error": smart_error,
    }
