import csv
import json
import os

from ask_ai import read_answer

# page shows first exam run. some of these are payments that tool could not answer
chosen_payments = ["E05", "E11", "E18", "E04", "E42", "E26", "E40", "E10", "E46", "E28", "E27", "E36"]

with open("data/exam_orders.csv") as orders_file:
    orders = list(csv.DictReader(orders_file))

with open("data/exam_payments.csv") as payments_file:
    payments = {}
    for payment in csv.DictReader(payments_file):
        payments[payment["payment_number"]] = payment

with open("data/exam_answers.json") as answers_file:
    right_answers = {}
    for right_answer in json.load(answers_file):
        right_answers[right_answer["payment_number"]] = right_answer

with open("ai_answers/exam_1.json") as ai_file:
    tool_answers = {}
    for tool_answer in json.load(ai_file):
        tool_answers[tool_answer["payment_number"]] = tool_answer

# payments that ai did not read were matched by rules, so these orders are already paid
paid_orders = []
for payment_number in right_answers:
    if payment_number not in tool_answers and right_answers[payment_number]["problem"] == "none":
        paid_orders = paid_orders + right_answers[payment_number]["orders"]

page_orders = []
for order in orders:
    page_orders.append({
        "number": int(order["order_number"]),
        "customer": order["customer"],
        "item": order["quantity"] + " x " + order["item"],
        "amount": order["amount"],
        "paid": int(order["order_number"]) in paid_orders,
    })

page_payments = []
for payment_number in chosen_payments:
    payment = payments[payment_number]
    tool_answer = tool_answers[payment_number]
    right_answer = right_answers[payment_number]
    ai_orders, ai_problem = read_answer(tool_answer["ai_words"])
    page_payments.append({
        "payer": payment["payer"],
        "amount": payment["amount"],
        "note": payment["note"],
        "date": payment["paid_date"],
        "right_orders": right_answer["orders"],
        "right_problem": right_answer["problem"],
        "ai_orders": ai_orders,
        "ai_problem": ai_problem,
        "ai_reason": tool_answer["ai_words"].splitlines()[0].replace("reason:", "").strip(),
        "tool_orders": tool_answer["orders"],
        "tool_problem": tool_answer["problem"],
        "why_not_sure": tool_answer["why_not_sure"],
        "seconds": tool_answer["seconds"],
    })

os.makedirs("docs", exist_ok=True)
with open("docs/data.js", "w") as data_file:
    data_file.write("const demo = " + json.dumps({"orders": page_orders, "payments": page_payments}, indent=1) + ";\n")

print("saved", len(page_payments), "payments and", len(page_orders), "orders for demo page")
