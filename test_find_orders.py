from find_orders import find_orders, find_other_payments, make_word_list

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


def test_first_letter_of_name_helps():
    payment = {"payer": "Tom B", "amount": "10.00", "note": "half"}
    assert find_orders(payment, word_list, 4, 1) == [2]


def test_other_half_is_found_but_not_payment_itself():
    first_half = {"payment_number": "P1", "payer": "Noor Haddad", "note": "half for 1034"}
    second_half = {"payment_number": "P2", "payer": "Noor H", "note": "rest of hoodie"}
    stranger = {"payment_number": "P3", "payer": "Peter Lang", "note": "gym"}
    assert find_other_payments(first_half, [first_half, second_half, stranger]) == [second_half]
