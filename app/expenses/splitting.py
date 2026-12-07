from decimal import Decimal 


class InvalidSplitError(ValueError):
    pass 


CENT = Decimal("0.01")


def equal_split(amount: Decimal, user_ids: list[int]) -> dict[int, Decimal]:
    """Split amount equally among user_ids to the cent
    
    Leftover cents go one each to the user_ids sorted in ascending order,
    ensuring the output is deterministic.
    """
    if amount <= 0:
        raise InvalidSplitError("Amount must be positive")
    if not user_ids:
        raise InvalidSplitError("At least one participant is required")
    if len(set(user_ids)) != len(user_ids):
        raise InvalidSplitError("Duplicate participants")
    
    cents = amount * 100
    if cents != cents.to_integral_value():
        raise InvalidSplitError("Amount cannot have more than 2 decimal places")
    total_cents = int(cents)

    count = len(user_ids)
    if total_cents < count:
        raise InvalidSplitError("Amount too small to give everyone at least 0.01")
    
    base, leftover = divmod(total_cents, count)

    shares: dict[int, Decimal] = {}
    for index, user_id in enumerate(sorted(user_ids)):
        share_cents = base 
        if leftover > 0:
            share_cents += 1
            leftover -= 1
        shares[user_id] = (Decimal(share_cents) / 100).quantize(CENT)

    return shares
