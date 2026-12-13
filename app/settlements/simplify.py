from dataclasses import dataclass
from decimal import Decimal 

CENT = Decimal("0.01")


class UnbalancedError(ValueError):
    pass 


@dataclass(frozen=True)
class Transfer:
    from_user_id: int 
    to_user_id: int 
    amount: Decimal 


def simplify_debts(nets: dict[int, Decimal]) -> list[Transfer]:
    """Turn net balances (positive = group owes money to that user, 
    negative = that user owes money to group). Greedy approach - repeatedly match
    biggest debtor with creditor (ties are broken by lowest user id).
    Produces atmost n - 1 transfers
    """
    cents: dict[int, int] = {}
    for user_id, net in nets.items():
        raw = net * 100
        if raw != raw.to_integral_value():
            raise UnbalancedError("Balances cannot have more than two decimal places")
        cents[user_id] = int(raw)

    if sum(cents.values()) != 0:
        raise UnbalancedError("Balances do not sum to zero")
    
    debtors = {u: -c for u, c in cents.items() if c < 0}
    creditors = {u: c for u, c in cents.items() if c > 0}

    transfers: list[Transfer] = []
    while debtors and creditors:
        debtor = min(debtors, key=lambda u: (-debtors[u], u))
        creditor = min(creditors, key=lambda u: (-creditors[u], u))
        amount = min(debtors[debtor], creditors[creditor])

        transfers.append(
            Transfer(debtor, creditor, (Decimal(amount) / 100).quantize(CENT))
        )

        debtors[debtor] -= amount 
        creditors[creditor] -= amount 
        if debtors[debtor] == 0:
            del debtors[debtor]
        if creditors[creditor] == 0:
            del creditors[creditor]

    return transfers