import os
import sys
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from openai import APIConnectionError, APIStatusError, NotFoundError
from psycopg import OperationalError
from pydantic import BaseModel

from ask_ai import ai_is_online, answer_payment, model_name, prepare_shop, read_orders
from checks import name_problem
from find_orders import find_orders, make_word_list
from load_data import fill_shop
from visitors import count_question, data_name, is_good_name, make_name, make_visitor_tables, open_shop

# online ai costs money, so there is limit for each day. 0 means no limit, like on my laptop
visitor_limit = int(os.environ.get("AI_VISITOR_LIMIT", "0"))
daily_limit = int(os.environ.get("AI_DAILY_LIMIT", "0"))

app = FastAPI(title="AI Payment Reconciler")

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
def read_shop(database):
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
    return {"order_count": order_count, "payments": list(payments.values())}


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
        return read_shop(database)


@app.post("/match")
def match_easy_payments(visitor: Visitor):
    with open("rules.sql") as rules_file:
        rules = rules_file.read()
    with open_shop(visitor) as database:
        database.execute(rules)
        return read_shop(database)


# page asks for one payment after other, so person sees each answer when it is ready
@app.post("/ask-ai/{payment_number}")
def ask_about_payment(payment_number: str, visitor: Visitor):
    with open_shop(visitor) as database:
        # answer of person is never changed by ai
        by_person = database.execute(
            "select 1 from results where payment_number = %s and found_by = 'person'", (payment_number,)
        ).fetchone()
        if by_person:
            raise HTTPException(409, "A person already decided about this payment.")
        shop = prepare_shop(database)
        for payment in shop["left_over"]:
            if payment["payment_number"] == payment_number:
                if not count_question(database, visitor, visitor_limit, daily_limit):
                    raise HTTPException(429, "The AI has answered enough questions for today. You can still choose the orders yourself.")
                try:
                    answer_payment(database, shop, payment)
                except (APIConnectionError, APIStatusError) as error:
                    if ai_is_online:
                        # visitor can not fix it, so real reason goes only to log
                        print("ai error:", error)
                        raise HTTPException(503, "The AI is busy. Wait a minute and try again, or choose the orders yourself.")
                    if isinstance(error, NotFoundError):
                        raise HTTPException(503, "The AI model is missing. Run this in Terminal: ollama pull " + model_name)
                    raise HTTPException(503, "The AI is not running. Open the Ollama app and try again.")
                return read_shop(database)
    raise HTTPException(404, "This payment does not wait for the AI.")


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
        return read_shop(database)


@app.post("/start-again")
def start_again(visitor: Visitor):
    with open_shop(visitor) as database:
        fill_shop(database, data_name)
        return read_shop(database)
