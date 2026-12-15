from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
import time
from backend.app.config import settings
from backend.app.database import get_db

router = APIRouter()

@router.get("")
async def health_check(db: AsyncSession = Depends(get_db)):
    db_status = "connected"
    status_code = 200
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
        status_code = 503

    payload = {
        "status": "healthy" if db_status == "connected" else "degraded",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "timestamp": time.time(),
        "database": db_status,
        "asr_adapter": "ready",
        "rag_adapter": "ready"
    }
    return JSONResponse(content=payload, status_code=status_code)
