import csv
import random
import shutil

# same number gives same orders each time
random.seed(7)

extra_orders = 4956
# more names, so shop is not full of same people
first_names = ["Sean", "Ana", "Paul", "Mina", "Jack", "Leila", "Conor", "Ines", "Yusuf", "Clara"]
last_names = ["Kelly", "Costa", "Ahmed", "Burke", "Singh", "Moreau", "Larsen", "Dunne", "Okafor", "Santos"]

with open("data/practice_orders.csv") as orders_file:
    orders = list(csv.DictReader(orders_file))

practice_customers = []
prices = {}
for order in orders:
    practice_customers.append(order["customer"])
    # new customers share names with old ones, so search is not too easy
    first_name, last_name = order["customer"].split()
    if first_name not in first_names:
        first_names.append(first_name)
    if last_name not in last_names:
        last_names.append(last_name)
    prices[order["item"]] = round(float(order["amount"]) / int(order["quantity"]), 2)

order_number = 10001
while len(orders) < 44 + extra_orders:
    customer = random.choice(first_names) + " " + random.choice(last_names)
    # practice customers get no new orders, or right answers would change
    if customer in practice_customers:
        continue
    item = random.choice(list(prices))
    quantity = random.choice([1, 1, 1, 2, 3])
    orders.append({
        "order_number": order_number,
        "customer": customer,
        "item": item,
        "quantity": quantity,
        "amount": f"{prices[item] * quantity:.2f}",
        "order_date": f"2026-12-{random.randint(1, 19):02d}",
    })
    order_number = order_number + 1

with open("data/big_orders.csv", "w", newline="") as big_file:
    writer = csv.DictWriter(big_file, fieldnames=list(orders[0]))
    writer.writeheader()
    writer.writerows(orders)

# payments stay same, only shop around them is bigger
shutil.copy("data/practice_payments.csv", "data/big_payments.csv")
shutil.copy("data/practice_answers.json", "data/big_answers.json")

print("orders in big shop:", len(orders))
