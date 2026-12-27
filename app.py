import os
import sys
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from psycopg import OperationalError
from pydantic import BaseModel

from ask_ai import read_orders
from checks import name_problem
from find_orders import find_orders, make_word_list
from jobs import add_jobs, lock_shop, read_jobs, remove_jobs, remove_waiting_jobs
from load_data import fill_shop
from visitors import data_name, is_good_name, make_name, make_visitor_tables, open_shop
from worker import start_workers

# app starts some workers itself. 0 means they run as own program: python worker.py 5
workers_in_app = int(os.environ.get("WORKERS_IN_APP", "2"))


@asynccontextmanager
async def run_workers(app):
    stop, threads = start_workers(workers_in_app)
    yield
    # workers do not take new payments. payment that is cut off stays in list, so it is not lost
    stop.set()


app = FastAPI(title="AI Payment Reconciler", lifespan=run_workers)

try:
    make_visitor_tables()
except OperationalError:
    sys.exit("database is not running. open docker and start this first: docker compose up -d --wait database")


# cookie remembers visitor, so everybody has own shop
def find_visitor(request: Request, response: Response):
    visitor = request.cookies.get("visitor")
    if not is_good_name(visitor):
        visitor = make_name()
        response.set_cookie(
            "visitor", visitor, max_age=24 * 60 * 60, httponly=True, samesite="lax", secure=request.url.scheme == "https"
        )
    return visitor


Visitor = Annotated[str, Depends(find_visitor)]


# collects everything that page needs
def read_shop(database, visitor):
    rows = database.execute(
        """
        select payments.payment_number, payer, amount, note, paid_date, results.order_number, problem, found_by, why
        from payments
        left join results on results.payment_number = payments.payment_number
        order by payments.payment_number, results.order_number
        """
    ).fetchall()

    # payment for two orders has two rows, so rows are joined again here
    payments = {}
    for payment_number, payer, amount, note, paid_date, order_number, problem, found_by, why in rows:
        if payment_number not in payments:
            payments[payment_number] = {
                "payment_number": payment_number,
                "payer": payer,
                # money goes as text, so it stays exact
                "amount": str(amount),
                "note": note,
                "paid_date": str(paid_date),
                "orders": [],
                # empty problem means payment still waits
                "problem": problem,
                "found_by": found_by,
                "why": why,
            }
        if order_number is not None:
            payments[payment_number]["orders"].append(order_number)

    order_count = database.execute("select count(*) from orders").fetchone()[0]
    return {"order_count": order_count, "payments": list(payments.values()), "jobs": read_jobs(database, visitor)}


# order is paid when one payment fits exactly, or when all its payments together are enough
def find_paid_orders(database, payment_number, orders):
    rows = database.execute(
        """
        select results.order_number, problem, amount
        from results
        join payments on payments.payment_number = results.payment_number
        where results.order_number is not null and results.payment_number <> %s
        """,
        (payment_number,),
    ).fetchall()

    paid_orders = []
    money = {}
    for order_number, problem, amount in rows:
        money[order_number] = money.get(order_number, 0) + amount
        if problem == "none" or money[order_number] >= orders[order_number]["amount"]:
            paid_orders.append(order_number)
    return paid_orders


# person decides about payments that wait, are not sure, or were decided by person before.
# gives payment, or says why not
def read_payment_for_person(database, payment_number):
    payment = database.execute(
        """
        select payer, amount, note
        from payments
        where payment_number = %s and payment_number not in (
            select payment_number from results where problem <> 'not sure' and found_by <> 'person'
        )
        """,
        (payment_number,),
    ).fetchone()
    if payment is None:
        raise HTTPException(404, "This payment does not need a person.")
    return {"payer": payment[0], "amount": payment[1], "note": payment[2]}


@app.get("/")
def show_page():
    return FileResponse("web/index.html")


@app.get("/shop")
def show_shop(visitor: Visitor):
    with open_shop(visitor) as database:
        return read_shop(database, visitor)


@app.post("/match")
def match_easy_payments(visitor: Visitor):
    with open("rules.sql") as rules_file:
        rules = rules_file.read()
    with open_shop(visitor) as database:
        lock_shop(database, visitor)
        # rules remove all old results, so old jobs make no sense any more
        remove_jobs(database, visitor)
        database.execute(rules)
        return read_shop(database, visitor)


# only puts payments in list and answers at once. workers do rest, also when page is closed
@app.post("/ask-ai")
def ask_about_payments(visitor: Visitor):
    with open_shop(visitor) as database:
        add_jobs(database, visitor)
        return read_shop(database, visitor)


@app.post("/stop")
def stop_asking(visitor: Visitor):
    with open_shop(visitor) as database:
        remove_waiting_jobs(database, visitor)
        return read_shop(database, visitor)


# gives all orders, most likely ones first
@app.get("/possible-orders/{payment_number}")
def show_possible_orders(payment_number: str, visitor: Visitor):
    with open_shop(visitor) as database:
        payment = read_payment_for_person(database, payment_number)
        orders = read_orders(database)
        paid_orders = find_paid_orders(database, payment_number, orders)

    best_first = find_orders(payment, make_word_list(orders.values()), len(orders), len(orders))
    for order_number in orders:
        if order_number not in best_first:
            best_first.append(order_number)

    possible_orders = []
    for order_number in best_first:
        order = orders[order_number]
        possible_orders.append({
            "order_number": order_number,
            "customer": order["customer"],
            "item": order["item"],
            "amount": str(order["amount"]),
            "paid": order_number in paid_orders,
        })
    return possible_orders


class Choice(BaseModel):
    orders: list[int]
    more_will_come: bool = False


@app.post("/choose/{payment_number}")
def save_choice(payment_number: str, choice: Choice, visitor: Visitor):
    with open_shop(visitor) as database:
        # worker can not give same order to other payment while person saves this one
        lock_shop(database, visitor)
        payment = read_payment_for_person(database, payment_number)
        orders = read_orders(database)
        # same order can not be chosen two times
        order_numbers = sorted(set(choice.orders))
        for order_number in order_numbers:
            if order_number not in orders:
                raise HTTPException(400, "Order " + str(order_number) + " does not exist.")

        database.execute("delete from results where payment_number = %s", (payment_number,))
        paid_orders = find_paid_orders(database, payment_number, orders)
        problem = name_problem(payment["amount"], order_numbers, orders, paid_orders, choice.more_will_come)
        for order_number in order_numbers or [None]:
            database.execute(
                "insert into results (payment_number, order_number, problem, found_by) values (%s, %s, %s, 'person')",
                (payment_number, order_number, problem),
            )
        return read_shop(database, visitor)


@app.post("/start-again")
def start_again(visitor: Visitor):
    with open_shop(visitor) as database:
        lock_shop(database, visitor)
        remove_jobs(database, visitor)
        fill_shop(database, data_name)
        return read_shop(database, visitor)
