from typing import Annotated 

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession 

from app.core.database import get_db 
from app.groups.dependencies import MemberGroup
from app.settlements import service 
from app.settlements.schemas import BalanceRead


router = APIRouter(prefix="/groups/{group_id}", tags=["settlements"])


@router.get("/balances", response_model=list[BalanceRead])
async def get_balances(
    group: MemberGroup,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await service.get_group_balances(db, group.id)