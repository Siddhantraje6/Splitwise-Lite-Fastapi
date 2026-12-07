from decimal import Decimal 

import pytest 

from app.expenses.splitting import InvalidSplitError, equal_split


def test_even_split():
    result = equal_split(Decimal("90.00"), [1, 2, 3])
    assert result == {1: Decimal("30.00"), 2: Decimal("30.00"), 3: Decimal("30.00")}


def test_leftover_cent_goes_to_lowest_id():
    result = equal_split(Decimal("100.00"), [1, 2, 3])
    assert result == {1: Decimal("33.34"), 2: Decimal("33.33"), 3: Decimal("33.33")}


def test_input_order_does_not_matter():
    assert equal_split(Decimal("100.00"), [3, 1, 2]) == equal_split(
        Decimal("100.00"), [1, 2, 3]
    )


def test_multiple_leftover_cents():
    result = equal_split(Decimal("0.05"), [1, 2, 3])
    assert result == {1: Decimal("0.02"), 2: Decimal("0.02"), 3: Decimal("0.01")}


def test_single_participant_gets_everything():
    assert equal_split(Decimal("12.34"), [7]) == {7: Decimal("12.34")}


def test_results_have_two_decimal_places():
    result = equal_split(Decimal("30"), [1, 2, 3])
    assert all(share.as_tuple().exponent == -2 for share in result.values())


def test_shares_always_sum_to_total_and_differ_by_at_most_one_cent():
    for total_cents in range(1, 2001):
        amount = Decimal(total_cents) / 100
        for count in range(1, 11):
            if total_cents < count:
                continue
            shares = list(equal_split(amount, list(range(1, count + 1))).values())
            assert sum(shares) == amount 
            assert max(shares) - min(shares) <= Decimal("0.01")


@pytest.mark.parametrize("amount", [Decimal("0"), Decimal("-5.00")])
def test_non_positive_amount_rejected(amount):
    with pytest.raises(InvalidSplitError):
        equal_split(amount, [1, 2])


def test_more_than_two_decimals_rejected():
    with pytest.raises(InvalidSplitError):
        equal_split(Decimal("10.005"), [1, 2])


def test_empty_participants_rejected():
    with pytest.raises(InvalidSplitError):
        equal_split(Decimal("10.00"), [])


def test_duplicate_participants_rejected():
    with pytest.raises(InvalidSplitError):
        equal_split(Decimal("10.00"), [1, 1, 2])


def test_amount_too_small_for_everyone_rejected():
    with pytest.raises(InvalidSplitError):
        equal_split(Decimal("0.02"), [1, 2, 3])