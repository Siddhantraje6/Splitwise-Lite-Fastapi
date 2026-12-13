from typing import Annotated 

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession 

from app.core.database import get_db 
from app.groups.dependencies import MemberGroup
from app.groups.service import NotGroupMemberError
from app.settlements import service 
from app.settlements.schemas import (
    BalanceRead, 
    SettlementCreate, 
    SettlementRead, 
    SettlementList,
    TransferRead
)


router = APIRouter(prefix="/groups/{group_id}", tags=["settlements"])


@router.get("/balances", response_model=list[BalanceRead])
async def get_balances(
    group: MemberGroup,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await service.get_group_balances(db, group.id)


@router.post(
    "/settlements",
    response_model=SettlementRead,
    status_code=status.HTTP_201_CREATED
)
async def record_settlement(
    data: SettlementCreate,
    group: MemberGroup,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    try:
        return await service.create_settlement(db, group.id, data)
    except NotGroupMemberError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"These users are not members of this group: {e.user_ids}"
        )
    

@router.get("/settlements", response_model=SettlementList)
async def list_settlments(
    group: MemberGroup,
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    items, total = await service.list_settlements(db, group.id, limit, offset)
    return SettlementList(items=items, total=total, limit=limit, offset=offset)


@router.get("/balances/simplified", response_model=list[TransferRead])
async def get_simplified_debts(
    group: MemberGroup,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await service.get_settlement_plan(db, group.id)