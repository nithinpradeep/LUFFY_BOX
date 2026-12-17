
from fastapi import APIRouter, HTTPException
import subprocess
from app.services.storage_service import get_physical_disks

router = APIRouter()


@router.get("/storage/disks")
async def list_storage_disks():
    """Return physical disks and their partition information."""

    try:
        return get_physical_disks()

    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=504,
            detail="Disk discovery command timed out",
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to discover storage devices: {exc}",
        )
