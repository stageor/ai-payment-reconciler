import json
import os
import sys
import time

from openai import APIConnectionError, APIStatusError, OpenAI

from checks import check_answer, is_clear_match
from database import open_database
from find_orders import find_orders, find_other_payments, make_word_list
from meaning import get_meant_item, get_numbers

# online other model and key can be used
model_name = os.environ.get("AI_MODEL", "gemma4:12b")

# questions are saved in questions folder
# ai is better when it sees whole small shop, so search starts only when shop is bigger
small_shop = 50
question_for_small_shop = "4_not_sure"
question_for_big_shop = "5_search"

# in big shop ai reads only this many orders. in shop with 5000 orders right one was always in first 20
orders_to_show = 20

# inside docker compose.yaml gives other address of same ai
ai_address = os.environ.get("AI_ADDRESS", "http://localhost:11434/v1")

# ai on this laptop needs no real key, online ai does
ai_key = os.environ.get("AI_KEY", "not-needed")
ai_is_online = ai_key != "not-needed"
ai = OpenAI(base_url=ai_address, api_key=ai_key)

# only model on this laptop knows this setting. it turns off long thinking
extra_settings = {"reasoning_effort": "none"}

# stops answer that never ends, normal answer is much shorter
longest_answer = 400

if ai_is_online:
    extra_settings = {}
    # some online models think before they answer, and thinking counts too
    longest_answer = 4000


# gives one line of text for each order
def write_order_lines(database):
    orders = database.execute(
        """
        select order_number, customer, item, quantity, amount, order_date,
            order_number in (select order_number from results where found_by = 'rule') as paid
        from orders
        order by order_number
        """
    ).fetchall()

    order_lines = {}
    for order_number, customer, item, quantity, amount, order_date, paid in orders:
        paid_word = "not paid yet"
        if paid:
            paid_word = "already paid"
        order_lines[order_number] = f"{order_number}, {customer}, {quantity} x {item}, {amount} euro, {order_date}, {paid_word}"
    return order_lines


def write_order_list(order_lines, shown_orders):
    if shown_orders == []:
        return "no order fits this payment"
    shown_lines = []
    for order_number in sorted(shown_orders):
        shown_lines.append(order_lines[order_number])
    return "\n".join(shown_lines)


def write_payment_list(payments):
    if payments == []:
        return "nothing"
    payment_lines = []
    for payment in payments:
        payment_lines.append(f"{payment['payer']}, {payment['amount']} euro, {payment['note']}, {payment['paid_date']}")
    return "\n".join(payment_lines)


def ask_ai(question):
    answer = ai.chat.completions.create(
        model=model_name,
        # zero means same question should get same answer each time
        temperature=0,
        max_tokens=longest_answer,
        messages=[{"role": "user", "content": question}],
        **extra_settings,
    )
    answer_text = answer.choices[0].message.content
    if answer_text is None:
        answer_text = ""
    # second number says how long question was
    return answer_text, answer.usage.prompt_tokens


def read_answer(answer_text):
    order_numbers = []
    problem = ""

    for line in answer_text.lower().replace("*", "").splitlines():
        line = line.strip()
        if line.startswith("orders:"):
            order_numbers = []
            for word in line.replace("orders:", "").replace(",", " ").split():
                word = word.strip("[]().#")
                if word.isdigit() and int(word) not in order_numbers:
                    order_numbers.append(int(word))
        if line.startswith("problem:"):
            problem = line.replace("problem:", "").strip(" .")

    return order_numbers, problem


def read_orders(database):
    orders = {}
    rows = database.execute("select order_number, customer, item, amount from orders").fetchall()
    for order_number, customer, item, amount in rows:
        orders[order_number] = {"order_number": order_number, "customer": customer, "item": item, "amount": amount}
    return orders


def read_paid_orders(database):
    paid_orders = []
    for (order_number,) in database.execute("select order_number from results where problem = 'none'").fetchall():
        paid_orders.append(order_number)
    return paid_orders


# collects everything that stays same for all questions
def prepare_shop(database):
    orders = read_orders(database)
    shop = {"orders": orders, "order_lines": write_order_lines(database)}

    shop["use_search"] = len(orders) > small_shop
    shop["question_name"] = question_for_small_shop
    if shop["use_search"]:
        shop["question_name"] = question_for_big_shop
        shop["word_list"] = make_word_list(orders.values())
        shop["items"] = []
        for order in orders.values():
            if order["item"] not in shop["items"]:
                shop["items"].append(order["item"])
        shop["item_numbers"] = get_numbers(shop["items"])

    with open("questions/" + shop["question_name"] + ".txt") as question_file:
        shop["empty_question"] = question_file.read()

    # all payments that rules do not understand
    left_over = database.execute(
        """
        select payment_number, payer, amount, note, paid_date
        from payments
        where payment_number not in (select payment_number from results where found_by = 'rule')
        order by payment_number
        """
    ).fetchall()
    shop["left_over"] = []
    for payment_number, payer, amount, note, paid_date in left_over:
        shop["left_over"].append({"payment_number": payment_number, "payer": payer, "amount": amount, "note": note, "paid_date": paid_date})
    return shop


# asks ai about one payment. this takes seconds and changes nothing in database
def ask_about_payment(shop, payment):
    shown_orders = list(shop["orders"])
    other_payments = shop["left_over"]
    if shop["use_search"]:
        meant_item = get_meant_item(payment["note"], shop["items"], shop["item_numbers"])
        shown_orders = find_orders(payment, shop["word_list"], len(shop["orders"]), orders_to_show, meant_item)
        other_payments = find_other_payments(payment, shop["left_over"])

    question = shop["empty_question"].replace("ALL_ORDERS", write_order_list(shop["order_lines"], shown_orders))
    question = question.replace("WAITING_PAYMENTS", write_payment_list(other_payments))
    question = question.replace("PAYER", payment["payer"])
    question = question.replace("AMOUNT", str(payment["amount"]))
    question = question.replace("PAID_DATE", str(payment["paid_date"]))
    question = question.replace("NOTE", payment["note"])

    start_time = time.time()
    answer_text, question_length = ask_ai(question)
    seconds = round(time.time() - start_time, 1)
    return {"shown_orders": shown_orders, "ai_words": answer_text, "seconds": seconds, "question_length": question_length}


# checks answer of ai and saves it. this is fast, and paid orders are read here, so they are fresh
def check_and_save(database, shop, payment, ai_words):
    # old answer of ai is removed, so payment can be asked again
    database.execute(
        "delete from results where payment_number = %s and found_by = 'ai'", (payment["payment_number"],)
    )
    orders = shop["orders"]
    paid_orders = read_paid_orders(database)

    order_numbers, problem = read_answer(ai_words)
    if shop["use_search"] and problem == "not sure" and is_clear_match(order_numbers, payment, orders, paid_orders):
        problem = "none"
    why_not_sure = check_answer(order_numbers, problem, payment, orders, paid_orders)
    if why_not_sure != "":
        order_numbers = []
        problem = "not sure"

    # no order and not sure are saved with empty order number
    for order_number in order_numbers or [None]:
        database.execute(
            "insert into results (payment_number, order_number, problem, found_by, why) values (%s, %s, %s, 'ai', %s)",
            (payment["payment_number"], order_number, problem, why_not_sure),
        )
    return order_numbers, problem, why_not_sure


# one payment from start to end, for running all payments one after other
def answer_payment(database, shop, payment):
    answer = ask_about_payment(shop, payment)
    order_numbers, problem, why_not_sure = check_and_save(database, shop, payment, answer["ai_words"])
    # saved after each answer, so nothing is lost if program stops
    database.commit()

    return {
        "payment_number": payment["payment_number"],
        "payer": payment["payer"],
        "amount": str(payment["amount"]),
        "note": payment["note"],
        "shown_orders": answer["shown_orders"],
        "orders": order_numbers,
        "problem": problem,
        "why_not_sure": why_not_sure,
        "ai_words": answer["ai_words"],
        "seconds": answer["seconds"],
        "question_length": answer["question_length"],
    }


# this part runs only when this file is started directly
if __name__ == "__main__":
    # word after ask_ai.py is name for file with answers
    answers_name = "last"
    if len(sys.argv) > 1:
        answers_name = sys.argv[1]

    # online ai allows only some words each minute. program waits and tries again
    if ai_is_online:
        ai = ai.with_options(max_retries=10)

    os.makedirs("ai_answers", exist_ok=True)
    saved_answers = []

    with open_database() as database:
        # old ai answers are removed, answers of rules stay
        database.execute("delete from results where found_by = 'ai'")
        shop = prepare_shop(database)

        print("orders in shop:", len(shop["orders"]), "  question:", shop["question_name"])
        print("model:", model_name)
        print("ai reads", len(shop["left_over"]), "payments, please wait...")
        print()

        for payment in shop["left_over"]:
            try:
                answer = answer_payment(database, shop, payment)
            except APIConnectionError:
                if ai_is_online:
                    sys.exit("online ai does not answer. check AI_ADDRESS and internet.")
                sys.exit("ai is not running. open ollama app and start again.")
            except APIStatusError as error:
                sys.exit(f"ai said no, error {error.status_code}: {error.message}")

            saved_answers.append(answer)
            with open("ai_answers/" + answers_name + ".json", "w") as answers_file:
                json.dump(saved_answers, answers_file, indent=2)

            print(answer["payment_number"], " ", answer["payer"].ljust(12), answer["note"].ljust(26), "->", answer["orders"], answer["problem"], " ", answer["why_not_sure"])

    print()
    print("finished")
