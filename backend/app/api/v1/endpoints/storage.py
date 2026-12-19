
import subprocess

from fastapi import APIRouter, HTTPException

from app.services.storage_service import (
    get_physical_disks,
    get_smart_report,
)

router = APIRouter()


@router.get("/storage/disks")
def list_storage_disks():
    """Return physical PiBOX storage devices and partitions."""

    try:
        return get_physical_disks()

    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=504,
            detail="Disk discovery command timed out",
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to discover storage devices",
        )


@router.get("/storage/disks/{disk_name}/smart")
def get_disk_smart(disk_name: str):
    """Return SMART information for a detected PiBOX disk."""

    try:
        disks = get_physical_disks()

        detected = any(
            disk["name"] == disk_name for disk in disks["disks"]
        )

        if not detected:
            raise HTTPException(
                status_code=404,
                detail="PiBOX disk not found",
            )

        return get_smart_report()

    except HTTPException:
        raise

    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=504,
            detail="SMART query timed out",
        )

    except subprocess.CalledProcessError:
        raise HTTPException(
            status_code=500,
            detail="Disk discovery failed",
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve SMART information",
        )
