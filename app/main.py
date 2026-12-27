import asyncio
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException

from app.core.config import settings
from app.database.engine import initialize_database
from app.engines.ollama import ollama
from app.api.web import router as web_router
from app.api.auth import require_auth, router as auth_router
from app.api.storage import router as storage_router
from app.services import scheduler
from app.api.backups import router as backups_router
from app.api.memories import router as memories_router
from app.api.chat import router as chat_router
from app.api.conversations import router as conversations_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await initialize_database()
    task = None
    if settings.BACKUP_INTERVAL_HOURS > 0:
        task = asyncio.create_task(scheduler.run())
    yield
    if task:
        task.cancel()


app = FastAPI(
    title=settings.KAIROVA_NAME,
    version=settings.KAIROVA_VERSION,
    description="Independent AI runtime and orchestration platform",
    lifespan=lifespan,
    dependencies=[Depends(require_auth)]
)


app.include_router(conversations_router)
app.include_router(chat_router)
app.include_router(web_router)
app.include_router(auth_router)
app.include_router(storage_router)
app.include_router(backups_router)
app.include_router(memories_router)




@app.get("/")
async def root():
    return {
        "name": settings.KAIROVA_NAME,
        "version": settings.KAIROVA_VERSION,
        "status": "online"
    }


@app.get("/api/health")
async def health():
    try:
        models = await ollama.models()
        return {
            "status": "healthy",
            "ollama": "connected",
            "available_models": len(models),
            "database": "initialized"
        }
    except Exception as error:
        return {
            "status": "degraded",
            "ollama": "disconnected",
            "error": str(error)
        }


@app.get("/api/models")
async def get_models():
    try:
        return {"models": await ollama.models()}
    except Exception as error:
        raise HTTPException(status_code=503, detail=str(error))
