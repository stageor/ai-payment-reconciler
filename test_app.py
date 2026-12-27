import os

import httpx
import pytest
from fastapi.testclient import TestClient
from openai import RateLimitError
from psycopg import OperationalError

from database import open_database

# on laptop database can be closed, then only these tests are left out. github always has database
try:
    open_database().close()
except OperationalError:
    if os.environ.get("CI"):
        raise
    pytest.skip("database is not running", allow_module_level=True)

import ask_ai
import worker as worker_file
from app import app
from jobs import add_jobs
from visitors import open_shop
from worker import Worker

browser = TestClient(app)


def count_waiting(shop):
    waiting = 0
    for payment in shop["payments"]:
        if payment["problem"] is None:
            waiting = waiting + 1
    return waiting


def test_page_opens():
    answer = browser.get("/")
    assert answer.status_code == 200
    assert "AI Payment Reconciler" in answer.text


def test_all_payments_wait_at_start():
    shop = browser.post("/start-again").json()
    assert shop["order_count"] == 44
    assert len(shop["payments"]) == 46
    assert count_waiting(shop) == 46


def test_button_matches_easy_payments():
    browser.post("/start-again")
    shop = browser.post("/match").json()
    assert count_waiting(shop) == 26
    second_payment = shop["payments"][1]
    assert second_payment["orders"] == [1003]
    assert second_payment["amount"] == "37.98"
    # answers are saved in database, so new visit shows them too
    assert browser.get("/shop").json() == shop


def test_payment_that_came_twice_is_seen():
    browser.post("/start-again")
    shop = browser.post("/match").json()
    problems = {}
    for payment in shop["payments"]:
        problems[payment["payment_number"]] = payment["problem"]
    assert problems["P14"] == "none"
    assert problems["P17"] == "paid twice"


# tests must not need real ai, so this one gives prepared answer
def use_prepared_answer(monkeypatch, answer_text):
    monkeypatch.setattr(ask_ai, "ask_ai", lambda question: (answer_text, 100))


# puts only this payment in list, and one worker does it. real page puts all of them in list
def ask_about(visitor, payment_number):
    visitor.get("/shop")
    name = visitor.cookies["visitor"]
    with open_shop(name) as database:
        add_jobs(database, name)
        database.execute("delete from public.jobs where visitor <> %s or payment_number <> %s", (name, payment_number))
    worker = Worker()
    result = worker.work_once()
    worker.database.close()
    return result, visitor.get("/shop").json()


def find_payment(shop, payment_number):
    for payment in shop["payments"]:
        if payment["payment_number"] == payment_number:
            return payment


def test_answer_of_ai_is_saved(monkeypatch):
    browser.post("/start-again")
    browser.post("/match")
    use_prepared_answer(monkeypatch, "reason: same name\norders: 1024\nproblem: none")
    result, shop = ask_about(browser, "P03")
    assert result == "done"
    assert find_payment(shop, "P03")["orders"] == [1024]
    assert count_waiting(shop) == 25


def test_wrong_answer_of_ai_goes_to_person(monkeypatch):
    browser.post("/start-again")
    browser.post("/match")
    use_prepared_answer(monkeypatch, "reason: same amount\norders: 1039\nproblem: none")
    payment = find_payment(ask_about(browser, "P45")[1], "P45")
    assert payment["orders"] == []
    assert payment["problem"] == "not sure"
    assert payment["why"] == "name does not fit"


def test_ai_is_not_asked_about_easy_payment():
    browser.post("/start-again")
    browser.post("/match")
    assert ask_about(browser, "P02")[0] is None


# makes one payment not sure, then person can decide
def make_not_sure(monkeypatch, payment_number):
    browser.post("/start-again")
    browser.post("/match")
    use_prepared_answer(monkeypatch, "reason: two orders fit\norders:\nproblem: not sure")
    ask_about(browser, payment_number)


def test_person_sees_best_orders_first(monkeypatch):
    make_not_sure(monkeypatch, "P43")
    possible_orders = browser.get("/possible-orders/P43").json()
    assert len(possible_orders) == 44
    first_two = [possible_orders[0]["order_number"], possible_orders[1]["order_number"]]
    assert sorted(first_two) == [1041, 1042]


def test_choice_of_person_is_saved_and_can_be_changed(monkeypatch):
    make_not_sure(monkeypatch, "P43")
    payment = find_payment(browser.post("/choose/P43", json={"orders": [1042]}).json(), "P43")
    assert payment["orders"] == [1042]
    assert payment["problem"] == "none"
    assert payment["found_by"] == "person"

    payment = find_payment(browser.post("/choose/P43", json={"orders": [1041]}).json(), "P43")
    assert payment["orders"] == [1041]
    # ai can not change it later
    result, shop = ask_about(browser, "P43")
    assert result is None
    assert find_payment(shop, "P43")["orders"] == [1041]


def test_program_names_problem_for_person(monkeypatch):
    make_not_sure(monkeypatch, "P42")
    answers = [
        [{"orders": [1037]}, "wrong amount"],
        [{"orders": [1037], "more_will_come": True}, "part payment"],
        [{"orders": []}, "no order"],
    ]
    for choice, problem in answers:
        shop = browser.post("/choose/P42", json=choice).json()
        assert find_payment(shop, "P42")["problem"] == problem


def test_person_can_not_choose_order_that_does_not_exist(monkeypatch):
    make_not_sure(monkeypatch, "P43")
    assert browser.post("/choose/P43", json={"orders": [9999]}).status_code == 400
    assert find_payment(browser.get("/shop").json(), "P43")["problem"] == "not sure"


def test_person_is_not_asked_about_matched_payment():
    browser.post("/start-again")
    browser.post("/match")
    assert browser.post("/choose/P02", json={"orders": [1004]}).status_code == 404


def test_order_paid_in_two_halves_is_paid(monkeypatch):
    make_not_sure(monkeypatch, "P42")
    use_prepared_answer(monkeypatch, "reason: half\norders: 1034\nproblem: part payment")
    for payment_number, is_paid in [["P01", False], ["P05", True]]:
        ask_about(browser, payment_number)
        for order in browser.get("/possible-orders/P42").json():
            if order["order_number"] == 1034:
                assert order["paid"] == is_paid


def test_visitors_do_not_see_each_other():
    other_browser = TestClient(app)
    browser.post("/start-again")
    other_browser.post("/start-again")
    browser.post("/match")
    assert count_waiting(browser.get("/shop").json()) == 26
    assert count_waiting(other_browser.get("/shop").json()) == 46


def test_strange_cookie_gets_new_shop():
    strange_browser = TestClient(app, cookies={"visitor": "x-drop-table-visitors"})
    answer = strange_browser.get("/shop")
    assert answer.status_code == 200
    assert len(answer.cookies["visitor"]) == 32


def test_old_shops_are_removed():
    old_browser = TestClient(app)
    old_browser.get("/shop")
    visitor = old_browser.cookies["visitor"]
    with open_database() as database:
        database.execute("update visitors set last_seen = now() - interval '2 days' where visitor = %s", (visitor,))
    # new visitor comes and cleans
    TestClient(app).get("/shop")
    with open_database() as database:
        left = database.execute(
            "select count(*) from information_schema.schemata where schema_name = %s", ("shop_" + visitor,)
        ).fetchone()[0]
    assert left == 0


def test_ai_stops_at_limit_but_person_can_go_on(monkeypatch):
    new_browser = TestClient(app)
    new_browser.post("/match")
    use_prepared_answer(monkeypatch, "reason: same name\norders: 1024\nproblem: none")
    monkeypatch.setattr(worker_file, "visitor_limit", 1)
    assert ask_about(new_browser, "P03")[0] == "done"
    result, shop = ask_about(new_browser, "P01")
    assert result == "limit"
    assert "enough questions" in shop["jobs"]["problem"]
    # start again does not give new questions
    new_browser.post("/start-again")
    new_browser.post("/match")
    assert ask_about(new_browser, "P01")[0] == "limit"
    shop = new_browser.post("/choose/P01", json={"orders": [1034], "more_will_come": True}).json()
    assert find_payment(shop, "P01")["problem"] == "part payment"


def test_daily_limit_counts_all_visitors(monkeypatch):
    use_prepared_answer(monkeypatch, "reason: same name\norders: 1024\nproblem: none")
    with open_database() as database:
        asked = database.execute("select coalesce(sum(questions), 0) from ai_questions where day = current_date").fetchone()[0]
    monkeypatch.setattr(worker_file, "daily_limit", asked + 1)
    assert ask_about(TestClient(app), "P03")[0] == "done"
    assert ask_about(TestClient(app), "P03")[0] == "limit"


# visitor of online app can not open ollama, so message must be different
def test_online_ai_is_busy(monkeypatch):
    def broken_ai(question):
        request = httpx.Request("POST", "http://ai")
        raise RateLimitError("too many words", response=httpx.Response(429, request=request), body=None)

    monkeypatch.setattr(ask_ai, "ask_ai", broken_ai)
    monkeypatch.setattr(ask_ai, "ai_is_online", True)
    visitor = TestClient(app)
    visitor.post("/match")
    result, shop = ask_about(visitor, "P01")
    # payment is not lost, it is tried again later
    assert result == "waiting"
    assert shop["jobs"]["open"] == 1
    assert "busy" in shop["jobs"]["problem"]
