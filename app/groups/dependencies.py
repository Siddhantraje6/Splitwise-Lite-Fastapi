from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import CurrentUser
from app.core.database import get_db
from app.groups.models import Group 
from app.groups.service import get_group_for_member


async def require_group_member(
    group_id: int,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
) -> Group:
    group = await get_group_for_member(db, group_id, current_user.id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found"
        )
    return group


MemberGroup = Annotated[Group, Depends(require_group_member)]