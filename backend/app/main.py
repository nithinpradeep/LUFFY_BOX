
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.endpoints import storage
from app.api.v1.endpoints import health, overview

app = FastAPI(
    title="LUFFY BOX API",
    description="Personal NAS and private cloud management API",
    version="0.1.0",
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

app.include_router(storage.router, prefix="/api/v1", tags=["Storage"])

@app.get("/")
async def root():
    return {
        "application": "LUFFY BOX",
        "message": "Welcome to LUFFY BOX API",
        "version": "0.1.0",
    }
