import csv
import json
import os
import random
import subprocess
import sys
import time
import urllib.request

from psycopg import OperationalError

from database import open_database, use_test_database
from jobs import add_jobs
from load_data import fill_shop
from visitors import make_visitor_tables, open_shop

# crash test: python heavy_tests.py crash
# speed test: python heavy_tests.py speed

shop_name = "0" * 32
ai_port = 11999
# short times, so test does not need hours. real app waits longer
settings = {
    "AI_ADDRESS": "http://127.0.0.1:" + str(ai_port) + "/v1", "AI_KEY": "not-needed",
    "AI_VISITOR_LIMIT": "0", "AI_DAILY_LIMIT": "0",
    "SECONDS_FOR_ANSWER": "3", "SPARE_SECONDS": "2",
}


def start_program(*words):
    return subprocess.Popen([sys.executable, *words], env={**os.environ, **settings}, stdout=subprocess.DEVNULL)


def count_questions():
    with urllib.request.urlopen("http://127.0.0.1:" + str(ai_port)) as answer:
        return json.loads(answer.read())["questions"]


def start_pretend_ai(seconds):
    pretend_ai = start_program("pretend_ai.py", str(ai_port), str(seconds))
    for number in range(50):
        try:
            count_questions()
            return pretend_ai
        except OSError:
            time.sleep(0.1)
    sys.exit("pretend ai did not start")


# messy practice payments are copied many times, so many payments want same order.
# only one of them may get it
def make_full_shop(payment_count):
    with open("data/practice_answers.json") as answers_file:
        messy = [answer["payment_number"] for answer in json.load(answers_file) if answer["kind"] != "easy"]
    with open("data/practice_payments.csv") as payments_file:
        payments = [payment for payment in csv.DictReader(payments_file) if payment["payment_number"] in messy]

    with open_shop(shop_name) as database:
        database.execute("delete from public.jobs")
        fill_shop(database, "practice")
        database.execute("delete from payments")
        for number in range(payment_count):
            payment = payments[number % len(payments)]
            database.execute(
                "insert into payments values (%s, %s, %s, %s, %s)",
                (f"T{number:05}", payment["payer"], payment["amount"], payment["note"], payment["paid_date"]),
            )
        add_jobs(database, shop_name)


def count_states():
    with open_database() as database:
        return dict(database.execute("select state, count(*) from jobs group by state").fetchall())


def is_finished(states):
    return "waiting" not in states and "working" not in states


def read_numbers():
    with open_shop(shop_name) as database:
        payments, with_result = database.execute(
            "select count(*), count(*) filter (where payment_number in (select payment_number from results)) from payments"
        ).fetchone()
        # one payment can pay two orders, so same order is looked at, not only same payment
        saved_twice = database.execute(
            "select count(*) from (select 1 from results group by payment_number, order_number having count(*) > 1) as twice"
        ).fetchone()[0]
        orders_paid_twice = database.execute(
            "select count(*) from (select 1 from results where problem = 'none' group by order_number having count(*) > 1) as twice"
        ).fetchone()[0]
        orders_paid = database.execute("select count(distinct order_number) from results where problem = 'none'").fetchone()[0]
    return payments, with_result, saved_twice, orders_paid, orders_paid_twice


def crash_test(payment_count=300, worker_count=5, seconds_between=1.0):
    make_full_shop(payment_count)
    pretend_ai = start_pretend_ai(0.5)
    workers = [start_program("worker.py", "1") for number in range(worker_count)]
    killed = 0
    start_time = time.time()
    states = count_states()
    print(payment_count, "payments,", worker_count, "workers. each second one worker is killed and new one starts")
    while not is_finished(states) and time.time() - start_time < 600:
        time.sleep(seconds_between)
        unlucky = random.randrange(worker_count)
        # kill is like pulling plug, worker can not say goodbye
        workers[unlucky].kill()
        workers[unlucky].wait()
        workers[unlucky] = start_program("worker.py", "1")
        killed = killed + 1
        states = count_states()
        if killed % 10 == 0:
            print("  killed", killed, "  done", states.get("done", 0))
    seconds = time.time() - start_time
    for worker in workers:
        worker.kill()
    questions = count_questions()
    pretend_ai.kill()

    payments, with_result, saved_twice, orders_paid, orders_paid_twice = read_numbers()
    print()
    print("workers killed:              ", killed)
    print("seconds:                     ", round(seconds))
    print("payments:                    ", payments)
    print("payments lost:               ", payments - with_result)
    print("answers saved two times:     ", saved_twice)
    print("orders paid:                 ", orders_paid)
    print("orders given to two payments:", orders_paid_twice)
    # answer that was on the way when worker died must be asked again, this is price of crash
    print("questions asked again:       ", questions - payments)
    return payments - with_result + saved_twice + orders_paid_twice == 0


def speed_test(payment_count=300, seconds_for_ai=0.5):
    print(payment_count, "payments, pretend ai needs", seconds_for_ai, "seconds for each")
    print()
    print("workers   seconds   payments in one minute   times faster")
    seconds_of_one = None
    pretend_ai = start_pretend_ai(seconds_for_ai)
    for worker_count in [1, 5, 10, 20]:
        make_full_shop(payment_count)
        # program needs moment to start, so clock starts at first finished payment
        workers = start_program("worker.py", str(worker_count))
        while count_states().get("done", 0) == 0:
            time.sleep(0.02)
        start_time = time.time()
        done_at_start = count_states().get("done", 0)
        states = count_states()
        while not is_finished(states):
            time.sleep(0.05)
            states = count_states()
        seconds = (time.time() - start_time) * payment_count / (payment_count - done_at_start)
        workers.kill()
        workers.wait()
        if seconds_of_one is None:
            seconds_of_one = seconds
        speed = payment_count / seconds * 60
        print(str(worker_count).rjust(7), str(round(seconds, 1)).rjust(9), str(round(speed)).rjust(24), str(round(seconds_of_one / seconds, 1)).rjust(14))
    pretend_ai.kill()


if __name__ == "__main__":
    test_name = ""
    if len(sys.argv) > 1:
        test_name = sys.argv[1]
    try:
        # own database, so running app does not take these payments
        use_test_database("shop_heavy")
        make_visitor_tables()
    except OperationalError:
        sys.exit("database is not running. open docker and start this first: docker compose up -d --wait database")

    if test_name == "crash":
        if not crash_test():
            sys.exit("crash test failed")
    elif test_name == "speed":
        speed_test()
    else:
        sys.exit("write crash or speed after heavy_tests.py")
