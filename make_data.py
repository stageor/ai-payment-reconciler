import csv
import json
import os
import random
from datetime import date, timedelta

# same number gives same made-up data each time
random.seed(25)

customers = [
    "Asha Kapoor", "Liam Byrne", "Noor Haddad", "Wei Chen", "Omar Farouk", "Nora Walsh",
    "Tom Keane", "Sofia Rossi", "Aoife Ryan", "Raj Mehta", "Emma Doyle", "Yusuf Khan",
    "Maria Silva", "Ivan Petrov", "Grace Murphy", "Kofi Mensah", "Lena Fischer", "Arun Nair",
    "Kate Quinn", "Diego Lopez", "Asha Pillai", "Tom Brennan",
]

# prices are in cents, because computer makes small mistakes with numbers like 0.1
prices = {
    "notebook": 650, "backpack": 4500, "desk lamp": 2999, "water bottle": 1450, "headphones": 5900,
    "calculator": 1899, "hoodie": 3500, "mug": 890, "umbrella": 1275, "chess set": 2250,
}

orders = []
payments = []


def make_order(customer, item, quantity=0):
    if quantity == 0:
        quantity = random.choice([1, 1, 1, 2, 3])
    order = {
        "order_number": 1001 + len(orders),
        "customer": customer,
        "item": item,
        "quantity": quantity,
        "cents": prices[item] * quantity,
        "order_date": date(2026, 12, 1) + timedelta(days=random.randint(0, 18)),
    }
    orders.append(order)
    return order


# right_orders and problem are right answers, tool never sees them
def make_payment(payer, cents, note, paid_date, right_orders, problem, kind):
    payments.append({
        "payer": payer,
        "cents": cents,
        "note": note,
        "paid_date": paid_date,
        "right_orders": right_orders,
        "problem": problem,
        "kind": kind,
    })


def some_days_after(order):
    return order["order_date"] + timedelta(days=random.randint(0, 5))


# people write own name in many ways
def messy_name(full_name):
    first_name, last_name = full_name.split(" ")
    return random.choice([
        first_name[0] + " " + last_name.upper(),
        last_name + " " + first_name,
        first_name + " " + last_name[0],
        full_name.lower(),
    ])


# each customer buys same item only one time, so messy notes still have one right answer
possible_orders = []
for customer in customers:
    for item in prices:
        possible_orders.append([customer, item])
random.shuffle(possible_orders)

# these customers are kept for payments that pay two orders together
customers_with_two_orders = ["Sofia Rossi", "Kofi Mensah"]
other_orders = []
for customer, item in possible_orders:
    if customer not in customers_with_two_orders:
        other_orders.append([customer, item])


def next_order():
    customer, item = other_orders.pop()
    return make_order(customer, item)


# easy: note has right order number and amount is right
for count in range(16):
    order = next_order()
    number = str(order["order_number"])
    note = random.choice(["order " + number, number, "#" + number, "payment for order " + number])
    make_payment(order["customer"], order["cents"], note, some_days_after(order), [order["order_number"]], "none", "easy")

# messy: no order number, only name and item
for count in range(6):
    order = next_order()
    first_name = order["customer"].split(" ")[0].lower()
    note = random.choice([first_name + " " + order["item"], order["item"] + " dec", "thanks for the " + order["item"]])
    make_payment(messy_name(order["customer"]), order["cents"], note, some_days_after(order), [order["order_number"]], "none", "messy")

# messy: someone from family pays
for count in range(3):
    order = next_order()
    first_name, last_name = order["customer"].split(" ")
    note = random.choice(["for " + first_name, first_name + "s " + order["item"], "paying for " + first_name.lower()])
    make_payment(random.choice(["M ", "J ", "D "]) + last_name, order["cents"], note, some_days_after(order), [order["order_number"]], "none", "messy")

# messy: two digits of order number are swapped
for count in range(3):
    order = next_order()
    number = str(order["order_number"])
    wrong_number = number[:2] + number[3] + number[2]
    if wrong_number == number:
        wrong_number = number[0] + number[2] + number[1] + number[3]
    make_payment(order["customer"], order["cents"], "order " + wrong_number, some_days_after(order), [order["order_number"]], "none", "messy")

# messy: one payment for two orders
for customer in customers_with_two_orders:
    first_item, second_item = random.sample(list(prices), 2)
    first_order = make_order(customer, first_item)
    second_order = make_order(customer, second_item)
    later_date = max(first_order["order_date"], second_order["order_date"]) + timedelta(days=1)
    note = random.choice(["both orders", first_item + " and " + second_item])
    make_payment(customer, first_order["cents"] + second_order["cents"], note, later_date, [first_order["order_number"], second_order["order_number"]], "none", "messy")

# messy: one order is paid in two parts
for count in range(2):
    order = next_order()
    first_part = order["cents"] // 2
    first_date = some_days_after(order)
    make_payment(order["customer"], first_part, "half for " + str(order["order_number"]), first_date, [order["order_number"]], "part payment", "messy")
    make_payment(messy_name(order["customer"]), order["cents"] - first_part, "rest of " + order["item"], first_date + timedelta(days=3), [order["order_number"]], "part payment", "messy")

# problem: same order is paid two times
for count in range(2):
    order = next_order()
    note = "order " + str(order["order_number"])
    first_date = some_days_after(order)
    make_payment(order["customer"], order["cents"], note, first_date, [order["order_number"]], "none", "easy")
    make_payment(order["customer"], order["cents"], note, first_date + timedelta(days=1), [order["order_number"]], "paid twice", "messy")

# problem: amount is wrong
for change in [-500, 900]:
    order = next_order()
    # small order can not lose 5 euro, so amount changes less there
    if order["cents"] + change <= 0:
        change = -100
    make_payment(order["customer"], order["cents"] + change, "order " + str(order["order_number"]), some_days_after(order), [order["order_number"]], "wrong amount", "messy")

# problem: order is never paid
never_paid_orders = []
for count in range(2):
    never_paid_orders.append(next_order())

# problem: payment has nothing to do with this shop
make_payment("Peter Lang", 3200, "gym december", date(2026, 12, 12), [], "no order", "messy")
make_payment("Hana Sato", 1899, "birthday dinner", date(2026, 12, 15), [], "no order", "messy")


def euro(cents):
    return str(cents // 100) + "." + str(cents % 100).zfill(2)


# bank shows payments by date, so list does not follow order numbers
random.shuffle(payments)
payments.sort(key=lambda payment: payment["paid_date"])

# unclear: nobody can know right order here, so right answer is not sure
unclear_date = date(2026, 12, 24)

# two customers have same first name and buy same item, payment has only first name
for first_name, item in [("Tom", "chess set"), ("Asha", "mug")]:
    for customer in customers:
        if customer.startswith(first_name + " "):
            make_order(customer, item, 1)
    make_payment(first_name, prices[item], item, unclear_date, [], "not sure", "unclear")

# amount and item fit to unpaid order, but nobody knows this payer
for stranger, order in zip(["Anna Weber", "Jonas Novak"], never_paid_orders):
    make_payment(stranger, order["cents"], order["item"], unclear_date, [], "not sure", "unclear")

os.makedirs("data", exist_ok=True)

with open("data/practice_orders.csv", "w", newline="") as orders_file:
    writer = csv.writer(orders_file)
    writer.writerow(["order_number", "customer", "item", "quantity", "amount", "order_date"])
    for order in orders:
        writer.writerow([order["order_number"], order["customer"], order["item"], order["quantity"], euro(order["cents"]), order["order_date"]])

answers = []
with open("data/practice_payments.csv", "w", newline="") as payments_file:
    writer = csv.writer(payments_file)
    writer.writerow(["payment_number", "payer", "amount", "note", "paid_date"])
    for position in range(len(payments)):
        payment = payments[position]
        payment_number = "P" + str(position + 1).zfill(2)
        writer.writerow([payment_number, payment["payer"], euro(payment["cents"]), payment["note"], payment["paid_date"]])
        answers.append({
            "payment_number": payment_number,
            "orders": payment["right_orders"],
            "problem": payment["problem"],
            "kind": payment["kind"],
        })

with open("data/practice_answers.json", "w") as answers_file:
    json.dump(answers, answers_file, indent=4)

print("orders:  ", len(orders))
print("payments:", len(payments))
print()
print("some payments:")
for payment in payments[:12]:
    print("  ", payment["payer"].ljust(16), euro(payment["cents"]).rjust(7), "  ", payment["note"])
