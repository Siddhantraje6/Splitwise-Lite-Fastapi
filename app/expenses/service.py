from datetime import date 

from sqlalchemy import func, select 
from sqlalchemy.ext.asyncio import AsyncSession 
from sqlalchemy.orm import selectinload

from app.expenses.models import Expense, ExpenseSplit
from app.expenses.schemas import ExpenseCreate
from app.expenses.splitting import equal_split
from app.groups.models import Group, GroupMember


class NotGroupMemberError(Exception):
    def __init__(self, user_ids: list[int]):
        self.user_ids = user_ids  


async def _ensure_all_members(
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
    

async def get_expense(
    db: AsyncSession,
    group_id: int, 
    expense_id: int 
) -> Expense | None:
    stmt = (
        select(Expense)
        .where(Expense.id == expense_id, Expense.group_id == group_id)
        .options(selectinload(Expense.splits))
        .execution_options(populate_existing=True)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def create_expense(
    db: AsyncSession,
    group: Group,
    data: ExpenseCreate 
) -> Expense:
    await _ensure_all_members(
        db, group.id, set(data.participant_ids) | {data.paid_by}
    )

    shares = equal_split(data.amount, data.participant_ids)

    expense = Expense(
        group_id=group.id,
        paid_by=data.paid_by,
        amount=data.amount,
        description=data.description,
        expense_date=data.expense_date or date.today(),

        splits=[
            ExpenseSplit(user_id = user_id, amount=share)
            for user_id, share in shares.items()
        ]
    )
    db.add(expense)
    await db.commit()

    return await get_expense(db, group.id, expense.id)

# filters + pagination
async def list_expenses(
    db: AsyncSession,
    group_id: int,
    *,
    paid_by: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = 20,
    offset: int = 0
) -> tuple[list[Expense], int]:
    filters = [Expense.group_id == group_id]
    if paid_by is not None:
        filters.append(Expense.paid_by == paid_by)
    if date_from is not None:
        filters.append(Expense.expense_date >= date_from)
    if date_to is not None:
        filters.append(Expense.expense_date <= date_to)

    total = (
        await db.execute(select(func.count()).select_from(Expense).where(*filters))
    ).scalar_one()

    stmt = (
        select(Expense)
        .where(*filters)
        .options(selectinload(Expense.splits))
        .order_by(Expense.expense_date.desc(), Expense.id.desc())
        .limit(limit)
        .offset(offset)
    )
    items = list((await db.execute(stmt)).scalars().all())
    return items, total 
