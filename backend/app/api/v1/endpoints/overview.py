
import psutil
from fastapi import APIRouter

router = APIRouter()


@router.get("/overview")
async def get_overview():
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    return {
        "application": "LUFFY BOX",
        "data_mode": "development",
        "system": {
            "cpu_usage": psutil.cpu_percent(interval=0.2),
            "memory": {
                "total_gb": round(memory.total / (1024 ** 3), 2),
                "used_gb": round(memory.used / (1024 ** 3), 2),
                "usage_percent": memory.percent,
            },
        },
        "storage": {
            "total_gb": round(disk.total / (1024 ** 3), 2),
            "used_gb": round(disk.used / (1024 ** 3), 2),
            "free_gb": round(disk.free / (1024 ** 3), 2),
            "usage_percent": disk.percent,
            "data_source": "development_system_root",
        },
        "raid": {
            "status": "NOT_CONFIGURED",
            "level": None,
        },
        "disks": [
            {
                "id": "disk-01",
                "name": "Development HDD 01",
                "model": "Simulated Seagate 1TB",
                "capacity_gb": 1000,
                "temperature": 34,
                "health": "HEALTHY",
                "data_source": "simulated",
            },
            {
                "id": "disk-02",
                "name": "Development HDD 02",
                "model": "Simulated HDD 1TB",
                "capacity_gb": 1000,
                "temperature": 32,
                "health": "HEALTHY",
                "data_source": "simulated",
            },
        ],
    }
