from datetime import date 
from typing import Annotated 

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession 

from app.core.database import get_db
from app.expenses import service 
from app.expenses.schemas import ExpenseCreate, ExpenseList, ExpenseRead
from app.groups.dependencies import MemberGroup


router = APIRouter(prefix="/groups/{group_id}/expenses", tags=["expenses"])


@router.post("", response_model=ExpenseRead, status_code=status.HTTP_201_CREATED)
async def create_expense(
    data: ExpenseCreate,
    group: MemberGroup,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    try:
        return await service.create_expense(db, group, data)
    except service.NotGroupMemberError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"These users are not memebers of this group: {e.user_ids}"
        )
    

@router.get("", response_model=ExpenseList)
async def list_expenses(
    group: MemberGroup,
    db: Annotated[AsyncSession, Depends(get_db)],
    paid_by: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="date_from must not be after date_to"
        )
    
    items, total = await service.list_expenses(
        db,
        group.id,
        paid_by=paid_by,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset
    )
    return ExpenseList(items=items, total=total, limit=limit, offset=offset)


@router.get("/{expense_id}", response_model=ExpenseRead)
async def get_expense(
    expense_id: int,
    group: MemberGroup,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    expense = await service.get_expense(db, group.id, expense_id)
    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    
    return expense