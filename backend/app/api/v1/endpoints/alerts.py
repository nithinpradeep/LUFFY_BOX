
from fastapi import APIRouter, HTTPException, Query

from app.models.alert import AlertCreate, AlertCategory
from app.services.alert_service import (
    create_or_update_alert,
    get_alerts,
    get_alert_by_id,
    acknowledge_alert,
    resolve_alert_by_id,
)


router = APIRouter()


@router.get("/alerts")
async def list_alerts(
    status: str | None = None,
    category: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
):
    alerts = get_alerts(
        status=status,
        category=category,
        limit=limit,
    )

    return {
        "count": len(alerts),
        "alerts": alerts,
    }


@router.get("/alerts/{alert_id}")
async def read_alert(alert_id: str):
    alert = get_alert_by_id(alert_id)

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Alert not found",
        )

    return alert


@router.post("/alerts", status_code=201)
async def create_alert(alert: AlertCreate):
    return create_or_update_alert(alert)


@router.patch("/alerts/{alert_id}/acknowledge")
async def acknowledge_existing_alert(alert_id: str):
    alert = acknowledge_alert(alert_id)

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Active alert not found",
        )

    return alert

@router.post("/alerts/{alert_id}/resolve")
async def resolve_existing_alert(alert_id: str):
    alert = resolve_alert_by_id(alert_id)

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Active or acknowledged alert not found",
        )

    return alert