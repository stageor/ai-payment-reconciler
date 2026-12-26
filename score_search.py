import csv
import json

from find_orders import find_orders, make_word_list

with open("data/practice_payments.csv") as payments_file:
    payments = list(csv.DictReader(payments_file))

right_orders = {}
with open("data/practice_answers.json") as answers_file:
    for answer in json.load(answers_file):
        # simple rules find easy payments, search is only for messy ones
        if answer["kind"] == "messy" and answer["orders"] != []:
            right_orders[answer["payment_number"]] = answer["orders"]

for shop_name in ["practice", "big"]:
    with open("data/" + shop_name + "_orders.csv") as orders_file:
        orders = list(csv.DictReader(orders_file))
    for order in orders:
        order["order_number"] = int(order["order_number"])
    word_list = make_word_list(orders)

    print("shop with", len(orders), "orders")
    for how_many in [1, 5, 10, 20]:
        found_count = 0
        missed = []
        for payment in payments:
            if payment["payment_number"] not in right_orders:
                continue
            found = find_orders(payment, word_list, len(orders), how_many)
            # payment for two orders needs both of them
            if set(right_orders[payment["payment_number"]]) <= set(found):
                found_count = found_count + 1
            else:
                missed.append(payment["payment_number"])
        print("  first", str(how_many).rjust(2), "orders:", found_count, "out of", len(right_orders), "  missed:", " ".join(missed))
