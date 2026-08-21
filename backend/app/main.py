"""
FLYYY.AI Backend Main Application.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.routers import policies, rules, scans


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initializes database tables on application startup."""
    try:
        await init_db()
    except Exception as e:
        print(f"[Startup Warning] Could not auto-initialize DB tables: {e}")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Enterprise Policy Parser & Deterministic Compliance Evaluation Engine API",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS for Vite React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all for dev flexibility
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(policies.router)
app.include_router(rules.router)
app.include_router(scans.router)


@app.get("/api/health", tags=["health"])
async def health_check():
    """Health check endpoint to verify backend status and configuration."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "offline_mode": settings.OFFLINE_MODE,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
