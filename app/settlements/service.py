from decimal import Decimal 

from sqlalchemy import func, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession 

from app.expenses.models import Expense, ExpenseSplit
from app.groups.models import GroupMember 
from app.groups.service import ensure_all_members
from app.settlements.models import Settlement 
from app.settlements.schemas import BalanceRead, SettlementCreate, TransferRead
from app.settlements.simplify import simplify_debts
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


async def get_member_net(db: AsyncSession, group_id: int, user_id: int) -> Decimal:
    ledger = _ledger(group_id)
    stmt = (
        select(func.coalesce(func.sum(ledger.c.delta), 0))
        .select_from(ledger)
        .where(ledger.c.user_id == user_id)
    )
    value = (await db.execute(stmt)).scalar_one()
    return Decimal(value).quantize(CENT)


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


async def create_settlement(
    db: AsyncSession,
    group_id: int,
    data: SettlementCreate
) -> Settlement:
    await ensure_all_members(db, group_id, {data.from_user_id, data.to_user_id})

    settlement = Settlement(
        group_id=group_id,
        from_user_id=data.from_user_id,
        to_user_id=data.to_user_id,
        amount=data.amount
    )

    db.add(settlement)
    await db.commit()
    await db.refresh(settlement) # loads created_at (db generated)
    return settlement


async def list_settlements(
    db: AsyncSession,
    group_id: int,
    limit: int = 20,
    offset: int = 0
) -> list[Settlement]:
    total = (
        await db.execute(
            select(func.count())
            .select_from(Settlement)
            .where(Settlement.group_id == group_id)
        )
    ).scalar_one()

    stmt = (
        select(Settlement)
        .where(Settlement.group_id == group_id)
        .order_by(Settlement.created_at.desc(), Settlement.id.desc())
        .limit(limit)
        .offset(offset)
    )
    items = list((await db.execute(stmt)).scalars().all())
    return items, total


async def get_settlement_plan(db: AsyncSession, group_id: int) -> list[TransferRead]:
    balances = await get_group_balances(db, group_id)
    names = {b.user_id: b.name for b in balances}
    nets = {b.user_id: b.net for b in balances}

    return [
        TransferRead(
            from_user_id=t.from_user_id,
            from_name=names[t.from_user_id],
            to_user_id=t.to_user_id,
            to_name=names[t.to_user_id],
            amount=t.amount 
        )
        for t in simplify_debts(nets)
    ]