from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import CurrentUser 
from app.core.database import get_db 
from app.groups import service 
from app.groups.dependencies import MemberGroup
from app.groups.schemas import (
    GroupCreate,
    GroupDetail,
    GroupRead,
    MemberAdd,
    MemberRead
)
from app.settlements import service as settlements_service


router = APIRouter(prefix="/groups", tags=["groups"])


@router.post("", response_model=GroupRead, status_code=status.HTTP_201_CREATED)
async def create_group(
    data: GroupCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db)
):
    return await service.create_group(db, data.name, current_user)


@router.get("", response_model=list[GroupRead])
async def list_my_groups(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db)
):
    return await service.list_groups_for_user(db, current_user.id)


@router.get("/{group_id}", response_model=GroupDetail)
async def get_group_detail(
    group: MemberGroup,
    db: AsyncSession = Depends(get_db)
):
    members = await service.list_members(db, group.id)
    return GroupDetail(
        id=group.id,
        name=group.name,
        created_by=group.created_by,
        created_at=group.created_at,
        members=members
    )


@router.post(
    "/{group_id}/members",
    response_model=list[MemberRead],
    status_code=status.HTTP_201_CREATED
)
async def add_group_member(
    data: MemberAdd,
    group: MemberGroup,
    db: AsyncSession = Depends(get_db)
):
    try:
        await service.add_member(db, group.id, data.email)
    except service.UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No user registered with this email"
        )
    except service.AlreadyMemberError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User already a member of this group"
        )
    return await service.list_members(db, group.id)


@router.delete("/{group_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_group_member(
    user_id: int,
    group: MemberGroup,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db)
):
    net = await settlements_service.get_member_net(db, group.id, user_id)
    try:
        await service.remove_member(db, group, user_id, current_user.id, net)
    except service.CannotRemoveCreatorError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The group creator cannot be removed"
        )
    except service.NotAllowedError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the group creator can remove other memebers"
        )
    except service.NotMemeberError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The user is not a member of this group"
        )
    except service.UnsettledBalanceError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This member has an unsettled balance; settle up before removing"
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)