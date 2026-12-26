from find_orders import find_orders, make_word_list
from meaning import get_closeness, note_has_item, pick_item

# short made-up numbers, so tests do not need ai
items = ["mug", "backpack"]
item_numbers = [[1, 0], [0, 1]]


def test_same_direction_is_one():
    assert round(get_closeness([1, 2], [2, 4]), 5) == 1


def test_closest_item_is_picked():
    assert pick_item([0.2, 0.9], items, item_numbers) == "backpack"


def test_nothing_is_picked_when_all_are_far():
    assert pick_item([-1, 0.1], items, item_numbers) == ""


def test_item_in_note_is_seen():
    assert note_has_item("grace mug", items)
    assert not note_has_item("rucksack", items)


def test_meant_item_helps_search():
    orders = [
        {"order_number": 1, "customer": "Noor Haddad", "item": "backpack", "amount": "45.00"},
        {"order_number": 2, "customer": "Noor Kelly", "item": "mug", "amount": "8.90"},
    ]
    word_list = make_word_list(orders)
    payment = {"payer": "Noor", "amount": "20.00", "note": "rucksack"}
    assert find_orders(payment, word_list, 2, 1, "backpack") == [1]
