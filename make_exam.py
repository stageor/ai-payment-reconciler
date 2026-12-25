import csv
import json
import random
from datetime import date, timedelta

# exam has new customers, new items and new kinds of mess. tool never saw them
random.seed(12)

customers = [
    "Niamh Kelly", "Conor Daly", "Fatima Rahman", "Jin Park", "Lucia Romano", "Amina Yusuf",
    "Carlos Vega", "Hannah Schmidt", "Rohan Gupta", "Mateo Cruz", "Yuki Tanaka", "Olga Ivanova",
    "Samuel Owusu", "Elif Demir", "Declan Burke", "Priya Menon", "Anton Berg", "Rosa Martins",
]

# prices are in cents
prices = {
    "jacket": 6400, "keyboard": 4250, "kettle": 2790, "scarf": 1500, "lunch box": 1120, "board game": 3340,
    "yoga mat": 2175, "speaker": 5490, "cap": 1260, "blanket": 3880, "plant pot": 930, "tripod": 2415,
}

orders = []
payments = []


def make_order(customer, item, quantity=0):
    if quantity == 0:
        quantity = random.choice([1, 1, 1, 2, 3])
    order = {
        "order_number": 2001 + len(orders),
        "customer": customer,
        "item": item,
        "quantity": quantity,
        "cents": prices[item] * quantity,
        "order_date": date(2026, 11, 1) + timedelta(days=random.randint(0, 20)),
    }
    orders.append(order)
    return order


# right_orders and problem are right answers, tool never sees them
def make_payment(payer, cents, note, paid_date, right_orders, problem, kind):
    right_numbers = []
    for order in right_orders:
        right_numbers.append(order["order_number"])
    payments.append({
        "payer": payer,
        "cents": cents,
        "note": note,
        "paid_date": paid_date,
        "right_orders": right_numbers,
        "problem": problem,
        "kind": kind,
    })


def some_days_after(order):
    return order["order_date"] + timedelta(days=random.randint(0, 5))


def messy_name(full_name):
    first_name, last_name = full_name.split(" ")
    return random.choice([
        full_name.upper(),
        last_name + " " + first_name,
        first_name[0] + ". " + last_name,
        first_name + " " + last_name[0] + ".",
    ])


# two letters change places, like when somebody types too fast
def swap_two_letters(word):
    position = random.randint(1, len(word) - 3)
    return word[:position] + word[position + 1] + word[position] + word[position + 2:]


# these customers are kept for payments that pay many orders together
customers_with_many_orders = ["Rosa Martins", "Anton Berg", "Elif Demir"]

# each customer buys same item only one time
other_orders = []
for customer in customers:
    for item in prices:
        if customer not in customers_with_many_orders:
            other_orders.append([customer, item])
random.shuffle(other_orders)


def next_order():
    customer, item = other_orders.pop()
    return make_order(customer, item)


# easy: number, amount and name are right
easy_orders = []
for count in range(12):
    order = next_order()
    easy_orders.append(order)
    number = str(order["order_number"])
    note = random.choice(["order " + number, "nr " + number, "invoice " + number, number + " thank you"])
    make_payment(order["customer"], order["cents"], note, some_days_after(order), [order], "none", "easy")

# messy: only name and item
for count in range(6):
    order = next_order()
    item = order["item"]
    note = random.choice(["for my new " + item, item + " november", "paid the " + item, "money for " + item])
    make_payment(messy_name(order["customer"]), order["cents"], note, some_days_after(order), [order], "none", "messy")

# messy: someone from family pays
for count in range(3):
    order = next_order()
    first_name, last_name = order["customer"].split(" ")
    note = random.choice(["gift for " + first_name, first_name + " asked me to pay", order["item"] + " of my cousin " + first_name])
    make_payment(random.choice(["B. ", "K. ", "S. "]) + last_name, order["cents"], note, some_days_after(order), [order], "none", "messy")

# new kind of mess: name has typing mistake
for count in range(2):
    order = next_order()
    first_name, last_name = order["customer"].split(" ")
    make_payment(first_name + " " + swap_two_letters(last_name), order["cents"], order["item"], some_days_after(order), [order], "none", "messy")

# messy: two digits of order number are swapped
for count in range(2):
    order = next_order()
    number = str(order["order_number"])
    wrong_number = number[:2] + number[3] + number[2]
    if wrong_number == number:
        wrong_number = number[0] + number[2] + number[1] + number[3]
    make_payment(order["customer"], order["cents"], "order " + wrong_number, some_days_after(order), [order], "none", "messy")

# new kind of mess: number in note is real, but it is order of other customer
for count in range(2):
    order = next_order()
    not_same_customer = []
    for easy_order in easy_orders:
        if easy_order["customer"] != order["customer"] and easy_order["cents"] != order["cents"]:
            not_same_customer.append(easy_order)
    other_number = random.choice(not_same_customer)["order_number"]
    make_payment(order["customer"], order["cents"], "order " + str(other_number), some_days_after(order), [order], "none", "messy")

# messy: one payment for two orders, and new one for three orders
for customer, how_many in [("Rosa Martins", 2), ("Anton Berg", 2), ("Elif Demir", 3)]:
    items = random.sample(list(prices), how_many)
    many_orders = []
    total = 0
    last_date = date(2026, 11, 1)
    for item in items:
        order = make_order(customer, item)
        many_orders.append(order)
        total = total + order["cents"]
        last_date = max(last_date, order["order_date"])
    if how_many == 3:
        note = "all three orders"
    else:
        note = random.choice(["my 2 orders", " + ".join(items)])
    make_payment(customer, total, note, last_date + timedelta(days=1), many_orders, "none", "messy")

# messy: order is paid in two parts, and new one where parts are not same size
for first_share, first_word, second_word in [(50, "part 1 of ", "part 2 of "), (30, "deposit for ", "remaining money for ")]:
    order = next_order()
    first_part = order["cents"] * first_share // 100
    first_date = some_days_after(order)
    make_payment(order["customer"], first_part, first_word + str(order["order_number"]), first_date, [order], "part payment", "messy")
    make_payment(messy_name(order["customer"]), order["cents"] - first_part, second_word + order["item"], first_date + timedelta(days=4), [order], "part payment", "messy")

# problem: same order is paid two times. second one has new kind of note without number
for second_note in ["number", "item"]:
    order = next_order()
    number_note = "order " + str(order["order_number"])
    first_date = some_days_after(order)
    make_payment(order["customer"], order["cents"], number_note, first_date, [order], "none", "easy")
    if second_note == "number":
        make_payment(order["customer"], order["cents"], number_note, first_date + timedelta(days=2), [order], "paid twice", "messy")
    else:
        make_payment(messy_name(order["customer"]), order["cents"], "for the " + order["item"], first_date + timedelta(days=2), [order], "paid twice", "messy")

# problem: amount is wrong. second and third are new, note has no number there
order = next_order()
make_payment(order["customer"], order["cents"] - 150, "order " + str(order["order_number"]), some_days_after(order), [order], "wrong amount", "messy")
order = next_order()
make_payment(order["customer"], order["cents"] - 200, order["item"], some_days_after(order), [order], "wrong amount", "messy")
order = next_order()
make_payment(messy_name(order["customer"]), order["cents"] + 300, order["item"] + " november", some_days_after(order), [order], "wrong amount", "messy")

# problem: order is never paid
never_paid_orders = []
for count in range(3):
    never_paid_orders.append(next_order())

# problem: payment has nothing to do with this shop
make_payment("Victor Hale", 45000, "rent december", date(2026, 11, 24), [], "no order", "messy")
make_payment("Ines Duarte", 2750, "concert ticket", date(2026, 11, 18), [], "no order", "messy")

# unclear: two customers have same name part and buy same item, payment has only this name
for first_customer, second_customer, payer, item in [("Ciara Nolan", "Emma Nolan", "Nolan", "blanket"), ("Peter Nowak", "Peter Kovacs", "Peter", "cap")]:
    make_order(first_customer, item, 1)
    make_order(second_customer, item, 1)
    make_payment(payer, prices[item], item, date(2026, 11, 25), [], "not sure", "unclear")

# unclear: amount and item fit to unpaid order, but nobody knows this payer
for stranger, order in zip(["Marek Dvorak", "Julia Sand"], never_paid_orders):
    make_payment(stranger, order["cents"], order["item"], date(2026, 11, 26), [], "not sure", "unclear")


def euro(cents):
    return str(cents // 100) + "." + str(cents % 100).zfill(2)


# bank shows payments by date
random.shuffle(payments)
payments.sort(key=lambda payment: payment["paid_date"])

with open("data/exam_orders.csv", "w", newline="") as orders_file:
    writer = csv.writer(orders_file)
    writer.writerow(["order_number", "customer", "item", "quantity", "amount", "order_date"])
    for order in orders:
        writer.writerow([order["order_number"], order["customer"], order["item"], order["quantity"], euro(order["cents"]), order["order_date"]])

answers = []
with open("data/exam_payments.csv", "w", newline="") as payments_file:
    writer = csv.writer(payments_file)
    writer.writerow(["payment_number", "payer", "amount", "note", "paid_date"])
    for position in range(len(payments)):
        payment = payments[position]
        payment_number = "E" + str(position + 1).zfill(2)
        writer.writerow([payment_number, payment["payer"], euro(payment["cents"]), payment["note"], payment["paid_date"]])
        answers.append({
            "payment_number": payment_number,
            "orders": payment["right_orders"],
            "problem": payment["problem"],
            "kind": payment["kind"],
        })

with open("data/exam_answers.json", "w") as answers_file:
    json.dump(answers, answers_file, indent=4)

print("exam orders:  ", len(orders))
print("exam payments:", len(payments))
for kind in ["easy", "messy", "unclear"]:
    count = 0
    for answer in answers:
        if answer["kind"] == kind:
            count = count + 1
    print("  ", kind, count)
