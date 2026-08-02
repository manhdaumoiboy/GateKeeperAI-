"""FastAPI application entry point cho GateKeeper Agent.

Requirements: 13.4, 14.6
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DatabaseError

from src.api.routes import router
from src.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    print(f"Starting {settings.app_name} in {settings.app_env} mode")
    yield
    print("Shutting down...")


app = FastAPI(
    title="AI20K Agent",
    description="GateKeeper AI Agent — quản lý pass khách chung cư",
    version="1.0.0",
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include router (routes already have full /api/v1 prefix)
app.include_router(router)


# Root health endpoint for basic health check
@app.get("/health")
async def health():
    """Basic health check — returns status ok."""
    return {"status": "ok"}


# Global exception handler: DatabaseError → 503
@app.exception_handler(DatabaseError)
async def database_error_handler(request: Request, exc: DatabaseError) -> JSONResponse:
    """Catch SQLAlchemy DatabaseError globally → 503 Service Unavailable."""
    return JSONResponse(
        status_code=503,
        content={"detail": "service_unavailable"},
    )
