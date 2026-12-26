import csv

from find_orders import find_orders, make_word_list
from meaning import get_meant_item, get_numbers

with open("data/big_orders.csv") as orders_file:
    orders = list(csv.DictReader(orders_file))
items = []
for order in orders:
    order["order_number"] = int(order["order_number"])
    if order["item"] not in items:
        items.append(order["item"])
word_list = make_word_list(orders)

# item names are turned into numbers only once, shop has only few different items
item_numbers = get_numbers(items)

# these notes never use same word as shop
with open("data/other_words_payments.csv") as payments_file:
    payments = list(csv.DictReader(payments_file))


# place 1 means right order is first in list
def get_place(payment, meant_item):
    all_found = find_orders(payment, word_list, len(orders), len(orders), meant_item)
    right_order = int(payment["right_order"])
    if right_order not in all_found:
        return len(orders)
    return all_found.index(right_order) + 1


places_by_word = []
places_with_meaning = []
right_items = 0
print("payer".ljust(9), "note".ljust(21), "ai thinks".ljust(14), "place by word", " place with meaning")
for payment in payments:
    meant_item = get_meant_item(payment["note"], items, item_numbers)
    if meant_item == payment["right_item"]:
        right_items = right_items + 1
    by_word = get_place(payment, "")
    with_meaning = get_place(payment, meant_item)
    places_by_word.append(by_word)
    places_with_meaning.append(with_meaning)
    print(payment["payer"].ljust(9), payment["note"].ljust(21), (meant_item or "nothing").ljust(14), str(by_word).rjust(13), str(with_meaning).rjust(19))


def count_near(places, how_many):
    count = 0
    for place in places:
        if place <= how_many:
            count = count + 1
    return count


print()
print("ai found right item:", right_items, "out of", len(payments))
for how_many in [1, 5, 10, 20, 50]:
    print("right order in first", str(how_many).rjust(2), "  by word:", str(count_near(places_by_word, how_many)).rjust(2), "  with meaning:", str(count_near(places_with_meaning, how_many)).rjust(2))
