from decimal import Decimal

from ask_ai import read_answer
from checks import check_answer, is_clear_match

# small made-up shop, tests do not need ai or database
orders = {
    1: {"customer": "Noor Haddad", "item": "calculator", "amount": Decimal("37.98")},
    2: {"customer": "Tom Keane", "item": "chess set", "amount": Decimal("22.50")},
    3: {"customer": "Tom Brennan", "item": "chess set", "amount": Decimal("22.50")},
    4: {"customer": "Diego Lopez", "item": "backpack", "amount": Decimal("135.00")},
    5: {"customer": "Grace Murphy", "item": "notebook", "amount": Decimal("6.50")},
    6: {"customer": "Grace Murphy", "item": "mug", "amount": Decimal("8.90")},
}


def make_payment(payer, amount, note):
    return {"payer": payer, "amount": Decimal(amount), "note": note}


def test_right_answer_is_accepted():
    payment = make_payment("Tom Brennan", "22.50", "chess set")
    assert check_answer([3], "none", payment, orders, []) == ""


def test_family_can_pay():
    payment = make_payment("D Murphy", "6.50", "for Grace")
    assert check_answer([5], "none", payment, orders, []) == ""


def test_one_payment_for_two_orders():
    payment = make_payment("Grace Murphy", "15.40", "both orders")
    assert check_answer([5, 6], "none", payment, orders, []) == ""


# ai said this payment is fine and invented old payment of 5 euro
def test_missing_money_is_found():
    payment = make_payment("Noor Haddad", "32.98", "order 1")
    assert check_answer([1], "none", payment, orders, []) == "money does not fit"
    assert check_answer([1], "wrong amount", payment, orders, []) == ""


def test_right_money_is_not_wrong_amount():
    payment = make_payment("Noor Haddad", "37.98", "calculator")
    assert check_answer([1], "wrong amount", payment, orders, []) == "money does not fit"


def test_part_payment_must_be_smaller():
    half = make_payment("Noor Haddad", "18.99", "half")
    too_much = make_payment("Noor Haddad", "50.00", "half")
    assert check_answer([1], "part payment", half, orders, []) == ""
    assert check_answer([1], "part payment", too_much, orders, []) == "money does not fit"


# ai said that name matches, but it does not
def test_stranger_is_not_matched():
    payment = make_payment("Anna Weber", "135.00", "backpack")
    assert check_answer([4], "none", payment, orders, []) == "name does not fit"


def test_two_toms_are_not_sure():
    payment = make_payment("Tom", "22.50", "chess set")
    assert check_answer([3], "none", payment, orders, []) == "order 2 fits too"


# if other tom already paid, only one order is left
def test_paid_order_is_not_counted_again():
    payment = make_payment("Tom", "22.50", "chess set")
    assert check_answer([3], "none", payment, orders, [2]) == ""
    assert check_answer([2], "none", payment, orders, [2]) == "order 2 is already paid"


def test_paid_twice_needs_first_payment():
    payment = make_payment("Diego Lopez", "135.00", "backpack")
    assert check_answer([4], "paid twice", payment, orders, [4]) == ""
    assert check_answer([4], "paid twice", payment, orders, []) == "order 4 is not paid yet"


def test_invented_order_is_not_used():
    payment = make_payment("Noor Haddad", "37.98", "order 99")
    assert check_answer([99], "none", payment, orders, []) == "order 99 does not exist"


def test_no_order_is_checked_too():
    gym = make_payment("Peter Lang", "32.00", "gym december")
    calculator = make_payment("Noor Haddad", "37.98", "order 99")
    assert check_answer([], "no order", gym, orders, []) == ""
    assert check_answer([], "no order", calculator, orders, []) == "order 1 has same name and amount"


def test_answer_of_ai_is_read():
    assert read_answer("reason: same name\norders: 1031, 1032\nproblem: none") == ([1031, 1032], "none")
    assert read_answer("**Orders:** [1034]\n**Problem:** Part payment.") == ([1034], "part payment")


def test_broken_answer_is_not_used():
    payment = make_payment("Noor Haddad", "37.98", "calculator")
    order_numbers, problem = read_answer("wait, let me look again")
    assert check_answer(order_numbers, problem, payment, orders, []) == "answer is not complete"


def test_too_careful_ai_is_helped():
    payment = make_payment("D Murphy", "6.50", "for Grace")
    assert is_clear_match([5], payment, orders, [])


def test_first_name_alone_stays_not_sure():
    payment = make_payment("Diego", "135.00", "backpack")
    assert not is_clear_match([4], payment, orders, [])


def test_wrong_money_or_paid_order_stays_not_sure():
    assert not is_clear_match([5], make_payment("Grace Murphy", "6.00", "notebook"), orders, [])
    assert not is_clear_match([5], make_payment("Grace Murphy", "6.50", "notebook"), orders, [5])
