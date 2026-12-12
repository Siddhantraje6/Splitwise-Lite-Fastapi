from decimal import Decimal 

from sqlalchemy import func, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession 

from app.expenses.models import Expense, ExpenseSplit
from app.groups.models import GroupMember 
from app.settlements.models import Settlement 
from app.settlements.schemas import BalanceRead
from app.users.models import User 

CENT = Decimal("0.01")


def _ledger(group_id: int):
    paid_for_expense = select(
        Expense.paid_by.label("user_id"),
        Expense.amount.label("delta")
    ).where(Expense.group_id == group_id)

    splits_owed = (
        select(
            ExpenseSplit.user_id.label("user_id"),
            (-ExpenseSplit.amount).label("delta")
        )
        .join(Expense, Expense.id == ExpenseSplit.expense_id)
        .where(Expense.group_id == group_id)
    )

    paid_for_splits = select(
        Settlement.from_user_id.label("user_id"),
        Settlement.amount.label("delta")
    ).where(Settlement.group_id == group_id)

    money_received_for_splits = select(
        Settlement.to_user_id.label("user_id"),
        (-Settlement.amount).label("delta")
    ).where(Settlement.group_id == group_id)

    return union_all(paid_for_expense, splits_owed, paid_for_splits, money_received_for_splits).subquery("ledger")


async def get_group_balances(db: AsyncSession, group_id: int) -> list[BalanceRead]:
    ledger = _ledger(group_id)
    net = func.coalesce(func.sum(ledger.c.delta), 0)

    stmt = (
        select(User.id, User.name, User.email, net.label("net"))
        .select_from(GroupMember)
        .join(User, User.id == GroupMember.user_id)
        .outerjoin(ledger, ledger.c.user_id == User.id)
        .where(GroupMember.group_id == group_id)
        .group_by(User.id, User.name, User.email)
        .order_by(User.id)   
    )
    rows = (await db.execute(stmt)).all()
    return [
        BalanceRead(
            user_id=r.id,
            name=r.name,
            email=r.email,
            net=Decimal(r.net).quantize(CENT),
        )
        for r in rows
    ]