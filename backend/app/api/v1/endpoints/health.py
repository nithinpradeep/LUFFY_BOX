
from fastapi import APIRouter

from app.db.mongodb import get_database

router = APIRouter()


@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "application": "LUFFY BOX",
        "api_version": "v1",
    }


@router.get("/health/database")
async def database_health_check():
    try:
        db = get_database()
        db.command("ping")

        return {
            "status": "connected",
            "database": db.name,
            "message": "MongoDB connection is healthy",
        }

    except Exception as error:
        return {
            "status": "disconnected",
            "message": str(error),
        }
