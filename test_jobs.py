import os
import threading
import time

import pytest
from fastapi.testclient import TestClient
from psycopg import OperationalError
from psycopg.errors import UniqueViolation

from database import open_database

# on laptop database can be closed, then only these tests are left out. github always has database
try:
    open_database().close()
except OperationalError:
    if os.environ.get("CI"):
        raise
    pytest.skip("database is not running", allow_module_level=True)

import ask_ai
from app import app
from jobs import most_tries
from worker import Worker


# new visitor with 26 payments in list, and nobody else in list
@pytest.fixture
def visitor():
    browser = TestClient(app)
    browser.post("/start-again")
    browser.post("/match")
    change_database("delete from jobs")
    shop = browser.post("/ask-ai").json()
    assert shop["jobs"]["open"] == 26
    yield browser
    change_database("delete from jobs")


def change_database(command, values=()):
    with open_database() as database:
        database.execute(command, values)


def count_states():
    with open_database() as database:
        return dict(database.execute("select state, count(*) from jobs group by state").fetchall())


def read_payment(browser, payment_number):
    for payment in browser.get("/shop").json()["payments"]:
        if payment["payment_number"] == payment_number:
            return payment


def give_answer(monkeypatch, answer_text, seconds=0):
    def ready_answer(question):
        time.sleep(seconds)
        return answer_text, 100

    monkeypatch.setattr(ask_ai, "ask_ai", ready_answer)


def test_pressing_button_two_times_adds_nothing(visitor):
    shop = visitor.post("/ask-ai").json()
    assert shop["jobs"]["open"] == 26


def test_many_workers_do_each_payment_once(visitor, monkeypatch):
    give_answer(monkeypatch, "orders:\nproblem: not sure", seconds=0.01)
    done = []

    def work_until_empty():
        worker = Worker()
        while worker.work_once() is not None:
            done.append(1)
        worker.database.close()

    threads = []
    for number in range(8):
        threads.append(threading.Thread(target=work_until_empty))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(done) == 26
    assert count_states() == {"done": 26}


def test_two_payments_can_not_get_same_order(visitor, monkeypatch):
    # P43 is from peter, two customers with this name bought cap. ai says first one both times
    change_database("delete from jobs where payment_number not in ('P43', 'P03')")
    both_have_answer = threading.Barrier(2)

    def same_answer(question):
        # both workers wait here, so both ask before any answer is saved
        both_have_answer.wait(timeout=10)
        return "orders: 1024\nproblem: none", 100

    monkeypatch.setattr(ask_ai, "ask_ai", same_answer)
    monkeypatch.setattr("checks.name_fits", lambda payment, order: True)
    monkeypatch.setattr("checks.money_fits", lambda problem, amount, order_total: True)
    monkeypatch.setattr("checks.find_same_amount", lambda payment, orders, paid_orders: [])
    threads = []
    for number in range(2):
        threads.append(threading.Thread(target=Worker().work_once))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    answers = [read_payment(visitor, "P03"), read_payment(visitor, "P43")]
    winners = [answer for answer in answers if answer["problem"] == "none"]
    losers = [answer for answer in answers if answer["problem"] == "not sure"]
    assert len(winners) == 1
    assert losers[0]["why"] == "order 1024 is already paid"


def test_dead_worker_loses_nothing(visitor, monkeypatch):
    change_database("delete from jobs where payment_number <> 'P03'")
    give_answer(monkeypatch, "orders: 1024\nproblem: none")

    # this worker takes payment and dies before it saves
    monkeypatch.setattr(Worker, "save", lambda *things: None)
    Worker().work_once()
    monkeypatch.undo()
    give_answer(monkeypatch, "orders: 1024\nproblem: none")
    assert count_states() == {"working": 1}
    # nobody can take it too early
    assert Worker().work_once() is None

    change_database("update jobs set taken_until = now() - interval '1 second'")
    assert Worker().work_once() == "done"
    assert read_payment(visitor, "P03")["orders"] == [1024]


def test_late_answer_of_slow_worker_is_not_saved(visitor, monkeypatch):
    change_database("delete from jobs where payment_number <> 'P03'")

    def slow_answer(question):
        # while first worker waits for ai, its time is over and other worker does payment
        change_database("update jobs set taken_until = now() - interval '1 second'")
        give_answer(monkeypatch, "orders: 1024\nproblem: none")
        assert Worker().work_once() == "done"
        return "orders:\nproblem: no order", 100

    monkeypatch.setattr(ask_ai, "ask_ai", slow_answer)
    assert "too late" in Worker().work_once()
    assert read_payment(visitor, "P03")["orders"] == [1024]


def test_person_is_faster_than_ai(visitor, monkeypatch):
    change_database("delete from jobs where payment_number <> 'P03'")

    def answer_after_person(question):
        visitor.post("/choose/P03", json={"orders": [1025]})
        return "orders: 1024\nproblem: none", 100

    monkeypatch.setattr(ask_ai, "ask_ai", answer_after_person)
    assert Worker().work_once() == "done"
    payment = read_payment(visitor, "P03")
    assert payment["found_by"] == "person"
    assert payment["orders"] == [1025]


def test_start_again_while_ai_thinks(visitor, monkeypatch):
    change_database("delete from jobs where payment_number <> 'P03'")

    def answer_after_new_start(question):
        visitor.post("/start-again")
        return "orders: 1024\nproblem: none", 100

    monkeypatch.setattr(ask_ai, "ask_ai", answer_after_new_start)
    Worker().work_once()
    assert read_payment(visitor, "P03")["problem"] is None


def test_program_gives_up_after_some_tries(visitor, monkeypatch):
    change_database("delete from jobs where payment_number <> 'P03'")

    def broken(question):
        raise ValueError("strange payment")

    monkeypatch.setattr(ask_ai, "ask_ai", broken)
    results = []
    for number in range(most_tries):
        results.append(Worker().work_once())
        # waiting time between tries is skipped here
        assert Worker().work_once() is None
        change_database("update jobs set try_after = now()")
    assert results == ["waiting"] * (most_tries - 1) + ["failed"]
    # person can still decide
    assert visitor.post("/choose/P03", json={"orders": [1024]}).status_code == 200


def test_stop_keeps_finished_answers(visitor, monkeypatch):
    give_answer(monkeypatch, "orders:\nproblem: not sure")
    Worker().work_once()
    shop = visitor.post("/stop").json()
    assert shop["jobs"]["open"] == 0
    assert len([payment for payment in shop["payments"] if payment["problem"] == "not sure"]) == 1


def test_database_refuses_same_result_two_times(visitor):
    name = visitor.cookies["visitor"]
    command = "insert into shop_" + name + ".results (payment_number, problem, found_by) values ('P03', 'no order', 'ai')"
    change_database(command)
    with pytest.raises(UniqueViolation):
        change_database(command)


# real app with workers inside. page only presses button and looks
def test_app_does_work_itself(visitor, monkeypatch):
    give_answer(monkeypatch, "orders:\nproblem: not sure")
    with TestClient(app, cookies=dict(visitor.cookies)) as page:
        for second in range(30):
            if page.get("/shop").json()["jobs"]["open"] == 0:
                break
            time.sleep(0.5)
    assert count_states() == {"done": 26}
