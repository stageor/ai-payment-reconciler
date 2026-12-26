from find_orders import find_orders, make_word_list

orders = [
    {"order_number": 1, "customer": "Tom Keane", "item": "chess set", "amount": "22.50"},
    {"order_number": 2, "customer": "Tom Brennan", "item": "chess set", "amount": "22.50"},
    {"order_number": 3, "customer": "Grace Murphy", "item": "mug", "amount": "8.90"},
    {"order_number": 4, "customer": "Grace Murphy", "item": "chess set", "amount": "22.50"},
]
word_list = make_word_list(orders)


def test_best_order_is_first():
    payment = {"payer": "G MURPHY", "amount": "8.90", "note": "grace mug"}
    assert find_orders(payment, word_list, 4, 2) == [3, 4]


def test_rare_name_wins_over_common_item():
    payment = {"payer": "brennan", "amount": "5.00", "note": "chess set"}
    assert find_orders(payment, word_list, 4, 1) == [2]


def test_unknown_words_find_nothing():
    payment = {"payer": "Peter Lang", "amount": "32.00", "note": "gym december"}
    assert find_orders(payment, word_list, 4, 5) == []
