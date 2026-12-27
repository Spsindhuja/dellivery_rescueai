"""Main FastAPI application for Dellivery RescueAI."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import tms, conversations, evaluations, operations
from app.db import Base, engine
from app.config import settings
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import logging
import asyncio
import base64
import secrets
from contextlib import asynccontextmanager
from fastapi import Request, Response
from app.db import SessionLocal
from app.services.conversation_service import ConversationService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create database tables
Base.metadata.create_all(bind=engine)

async def reminder_loop():
    while True:
        await asyncio.sleep(900)
        try:
            with SessionLocal() as db:
                ConversationService.send_reminders(db)
        except Exception:
            logger.error("Reminder run failed")


@asynccontextmanager
async def lifespan(_app):
    task = asyncio.create_task(reminder_loop())
    yield
    task.cancel()


app = FastAPI(
    lifespan=lifespan,
    title="Dellivery RescueAI",
    description="AI-powered system for rescuing failed deliveries and reducing RTO costs",
    version="1.0.0",
)

@app.middleware("http")
async def require_login(request: Request, call_next):
    path = request.url.path
    public = path in ("/", "/health") or path.startswith("/api/eval/")
    if settings.OPS_PASSWORD and not public and request.method != "OPTIONS":
        expected = "Basic " + base64.b64encode(f"ops:{settings.OPS_PASSWORD}".encode()).decode()
        given = request.headers.get("authorization", "")
        if not secrets.compare_digest(given.encode(), expected.encode()):
            return Response("Login required", 401, {"WWW-Authenticate": "Basic"})
    return await call_next(request)


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(tms.router, prefix="/api", tags=["TMS"])
app.include_router(conversations.router, prefix="/api", tags=["Conversations"])
if settings.EVALUATION_MODE:
    app.include_router(evaluations.router, prefix="/api", tags=["Evaluations"])
app.include_router(operations.router, prefix="/api", tags=["Operations"])

app.mount("/ui", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="ui")

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint."""
    return {
        "message": "Dellivery RescueAI API",
        "version": "1.0.0",
        "docs": "/docs",
    }

@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "rescueai-backend"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)