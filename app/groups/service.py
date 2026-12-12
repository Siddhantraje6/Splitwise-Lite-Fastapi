from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.groups.models import Group, GroupMember
from app.groups.schemas import MemberRead
from app.users.models import User
from app.users.service import get_user_by_email


# Exceptions
class UserNotFoundError(Exception):
    pass 

class AlreadyMemberError(Exception):
    pass 

class NotMemeberError(Exception):
    pass 

class NotAllowedError(Exception):
    pass 

class CannotRemoveCreatorError(Exception):
    pass 

class NotGroupMemberError(Exception):
    def __init__(self, user_ids: list[int]):
        self.user_ids = user_ids  

class UnsettledBalanceError(Exception):
    pass 


async def ensure_all_members(
    db: AsyncSession,
    group_id: int,
    user_ids: set[int]
) -> None:
    stmt = select(GroupMember.user_id).where(
        GroupMember.group_id == group_id,
        GroupMember.user_id.in_(user_ids)
    )
    found = set((await db.execute(stmt)).scalars().all())
    missing = user_ids - found 
    if missing:
        raise NotGroupMemberError(sorted(missing))
    

async def create_group(
    db: AsyncSession,
    name: str,
    creator: User
) -> Group:
    group = Group(name=name, created_by=creator.id)
    db.add(group)
    await db.flush() # sends INSERT query, but no commit yet
    db.add(GroupMember(group_id=group.id, user_id=creator.id))
    await db.commit()
    await db.refresh(group)
    return group


async def get_group(
    db: AsyncSession,
    group_id: int
) -> Group | None:
    return await db.get(Group, group_id)


async def is_member(
    db: AsyncSession,
    group_id: int,
    user_id: int 
) -> bool:
    membership = await db.get(GroupMember, (group_id, user_id))
    return membership is not None 


async def list_groups_for_user(
    db: AsyncSession,
    user_id: int 
) -> list[Group]:
    stmt = (
        select(Group)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(GroupMember.user_id == user_id)
        .order_by(Group.created_at.desc(), Group.id.desc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def list_members(
    db: AsyncSession,
    group_id: int
) -> list[MemberRead]:
    stmt = (
        select(User.id, User.name, User.email, GroupMember.joined_at)
        .join(GroupMember, GroupMember.user_id == User.id)
        .where(GroupMember.group_id == group_id)
        .order_by(GroupMember.joined_at, User.id)
    )
    rows = (await db.execute(stmt)).all()
    return [
        MemberRead(user_id=r.id, name=r.name, email=r.email, joined_at=r.joined_at)
        for r in rows
    ]


async def add_member(
    db: AsyncSession,
    group_id: int,
    email: str
) -> None:
    user = await get_user_by_email(db, email)
    if user is None:
        raise UserNotFoundError
    db.add(GroupMember(group_id=group_id, user_id=user.id))
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise AlreadyMemberError from None 
    

async def remove_member(
    db: AsyncSession,
    group: Group,
    target_user_id: int,
    acting_user_id: int,
    target_net: Decimal   
) -> None:
    if target_user_id == group.created_by:
        raise CannotRemoveCreatorError
    # non group owners can remove themselves from the group
    if acting_user_id != group.created_by and acting_user_id != target_user_id:
        raise NotAllowedError
    membership = await db.get(GroupMember, (group.id, target_user_id))
    if membership is None:
        raise NotMemeberError
    if target_net != 0:
        raise UnsettledBalanceError
    await db.delete(membership)
    await db.commit()


async def get_group_for_member(
    db: AsyncSession,
    group_id: int,
    user_id: int 
) -> Group | None:
    stmt = (
        select(Group)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(Group.id == group_id, GroupMember.user_id == user_id)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()