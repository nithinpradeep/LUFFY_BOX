
from contextlib import asynccontextmanager
from app.db.alert_indexes import create_alert_indexes
from app.api.v1.endpoints import alerts
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.endpoints import events

from app.api.v1.endpoints import storage
from app.api.v1.endpoints import health, overview
from app.db.mongodb import (
    connect_to_mongodb,
    close_mongodb_connection,
)

import asyncio
from app.services.monitoring_scheduler import monitoring_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connect to MongoDB.
    connect_to_mongodb()

    # Initialize database indexes.
    create_alert_indexes()

    print("LUFFY BOX database initialization completed")

    # Start background monitoring.
    stop_monitoring = asyncio.Event()

    monitoring_task = asyncio.create_task(
        monitoring_loop(stop_monitoring)
    )

    app.state.monitoring_task = monitoring_task

    print("LUFFY BOX background monitoring enabled")

    yield

    # Stop monitoring gracefully before closing MongoDB.
    stop_monitoring.set()
    await monitoring_task

    close_mongodb_connection()


app = FastAPI(
    title="LUFFY BOX API",
    description="Personal NAS and private cloud management API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://127.0.0.1:4200",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    health.router,
    prefix="/api/v1",
    tags=["Health"],
)

app.include_router(
    overview.router,
    prefix="/api/v1",
    tags=["NAS Overview"],
)

app.include_router(
    storage.router,
    prefix="/api/v1",
    tags=["Storage"],
)

app.include_router(
    alerts.router,
    prefix="/api/v1",
    tags=["Alerts"],
)

app.include_router(
    events.router,
    prefix="/api/v1",
    tags=["System Events"],
)

@app.get("/")
async def root():
    return {
        "application": "LUFFY BOX",
        "message": "Welcome to LUFFY BOX API",
        "version": "0.1.0",
    }
