import json
import sys

from database import open_database

# word after score.py says which data to check
data_name = "practice"
if len(sys.argv) > 1:
    data_name = sys.argv[1]

with open("data/" + data_name + "_answers.json") as answers_file:
    right_answers = json.load(answers_file)

with open_database() as database:
    rows = database.execute("select payment_number, order_number, problem from results").fetchall()
    all_orders = database.execute("select order_number from orders").fetchall()

# one payment can have two rows, so orders are collected in list
found = {}
for payment_number, order_number, problem in rows:
    if payment_number not in found:
        found[payment_number] = {"orders": [], "problem": problem}
    if order_number is not None:
        found[payment_number]["orders"].append(order_number)

marks = {
    "easy": {"right": 0, "wrong": 0, "no answer": 0},
    "messy": {"right": 0, "wrong": 0, "no answer": 0},
    # nobody can know these, so not sure is right answer
    "unclear": {"right": 0, "wrong": 0, "no answer": 0},
}
really_paid_orders = []

for right_answer in right_answers:
    payment_number = right_answer["payment_number"]
    really_paid_orders = really_paid_orders + right_answer["orders"]

    if payment_number not in found:
        mark = "no answer"
    elif sorted(found[payment_number]["orders"]) == sorted(right_answer["orders"]) and found[payment_number]["problem"] == right_answer["problem"]:
        mark = "right"
    elif found[payment_number]["problem"] == "not sure":
        mark = "no answer"
    else:
        mark = "wrong"
        print("wrong:", payment_number, " tool said", found[payment_number]["orders"], found[payment_number]["problem"], " right is", right_answer["orders"], right_answer["problem"])
    marks[right_answer["kind"]][mark] = marks[right_answer["kind"]][mark] + 1


def print_row(name, right, wrong, no_answer):
    print(name.ljust(10), str(right).rjust(6), str(wrong).rjust(7), str(no_answer).rjust(11))


print_row("", "right", "wrong", "no answer")
together = {"right": 0, "wrong": 0, "no answer": 0}
for kind in marks:
    print_row(kind, marks[kind]["right"], marks[kind]["wrong"], marks[kind]["no answer"])
    for mark in together:
        together[mark] = together[mark] + marks[kind][mark]
print_row("together", together["right"], together["wrong"], together["no answer"])

# shop sends reminder for each order that has no payment
paid_orders = []
for answer in found.values():
    paid_orders = paid_orders + answer["orders"]

reminders = 0
wrong_reminders = 0
for (order_number,) in all_orders:
    if order_number not in paid_orders:
        reminders = reminders + 1
        if order_number in really_paid_orders:
            wrong_reminders = wrong_reminders + 1

print()
print("orders that look unpaid:", reminders)
print("customers who paid, but would get reminder:", wrong_reminders)
