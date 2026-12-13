import random 
from decimal import Decimal 

import pytest 

from app.settlements.simplify import Transfer, UnbalancedError, simplify_debts


def D(value: str) -> Decimal:
    return Decimal(value)


def apply(nets: dict[int, Decimal], transfers: list[Transfer]) -> dict[int, Decimal]:
    result = dict(nets)
    for t in transfers:
        result[t.from_user_id] += t.amount 
        result[t.to_user_id] -= t.amount 
    return result 


def test_everyone_settled_returns_nothing():
    assert simplify_debts({1: D("0"), 2: D("0.00"), 3: D("0")}) == []


def test_single_debtor_single_creditor():
    result = simplify_debts({1: D("25.50"), 2: D("-25.50")})
    assert result == [Transfer(2, 1, D("25.50"))]


def test_single_debtor_many_creditors():
    result = simplify_debts({1: D("30"), 2: D("20"), 3: D("-50")})
    assert result == [Transfer(3, 1, D("30")), Transfer(3, 2, D("20"))]


def test_single_creditor_many_debtors():
    result = simplify_debts({1: D("90"), 2: D("-60"), 3: D("-30")})
    assert result == [Transfer(2, 1, D("60")), Transfer(3, 1, D("30"))]


def test_chain_collapses_to_one_transfer():
    result = simplify_debts({1: D("-10"), 2: D("0"), 3: D("10")})
    assert result == [Transfer(1, 3, D("10"))]


def test_five_person_group_needs_four_transfers():
    nets = {1: D("50"), 2: D("30"), 3: D("-20"), 4: D("-40"), 5: D("-20")}
    result = simplify_debts(nets)
    assert result == [
        Transfer(4, 1, D("40")),
        Transfer(3, 2, D("20")),
        Transfer(5, 1, D("10")),
        Transfer(5, 2, D("10")),
    ]


def test_realistic_balances_from_our_project():
    nets = {1: D("163.91"), 2: D("-70.58"), 3: D("-93.33")}
    result = simplify_debts(nets)
    assert result == [Transfer(3, 1, D("93.33")), Transfer(2, 1, D("70.58"))]


def test_one_cent_differences():
    assert simplify_debts({1: D("0.01"), 2: D("-0.01")}) == [
        Transfer(2, 1, D("0.01"))
    ]
    result = simplify_debts({1: D("0.02"), 2: D("-0.01"), 3: D("-0.01")})
    assert result == [Transfer(2, 1, D("0.01")), Transfer(3, 1, D("0.01"))]


def test_result_does_not_depend_on_dict_order():
    a = {1: D("50"), 2: D("30"), 3: D("-20"), 4: D("-40"), 5: D("-20")}
    b = dict(reversed(list(a.items())))
    assert simplify_debts(a) == simplify_debts(b)


def test_input_is_not_mutated():
    nets = {1: D("10"), 2: D("-10")}
    simplify_debts(nets)
    assert nets == {1: D("10"), 2: D("-10")}


def test_amounts_have_two_decimal_places():
    result = simplify_debts({1: D("10"), 2: D("-10")})
    assert result[0].amount.as_tuple().exponent == -2


def test_unbalanced_input_rejected():
    with pytest.raises(UnbalancedError):
        simplify_debts({1: D("10"), 2: D("-9.99")})


def test_more_than_two_decimals_rejected():
    with pytest.raises(UnbalancedError):
        simplify_debts({1: D("10.005"), 2: D("-10.005")})


def test_random_groups_always_settle_exactly():
    rng = random.Random(42)
    for _ in range(2000):
        size = rng.randint(2, 10)
        cents = [rng.randint(-100_000, 100_000) for _ in range(size - 1)]
        cents.append(-sum(cents)) # ensures sum is 0
        nets = {i + 1: D(c) / 100 for i, c in enumerate(cents)}

        transfers = simplify_debts(nets)

        assert all(t.amount > 0 for t in transfers)
        assert all(t.from_user_id != t.to_user_id for t in transfers)
        assert all(v == 0 for v in apply(nets, transfers).values())
        nonzero = sum(1 for v in nets.values() if v != 0)
        assert len(transfers) <= max(nonzero - 1, 0) # n - 1
