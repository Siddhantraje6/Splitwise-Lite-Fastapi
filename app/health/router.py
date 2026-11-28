from fastapi import APIRouter, Depends, HTTPException 
from pydantic import BaseModel
from sqlalchemy import text 
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db 


router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str 
    database: str 


@router.get("/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError):
        raise HTTPException(
            status_code=503,
            detail="Database Unavailable"
        )
    return HealthResponse(
        status="ok",
        database="connected"
    )