import os
import signal
import sys
import threading

from openai import APIConnectionError, APIStatusError, NotFoundError
from psycopg import OperationalError, sql

import ask_ai
from database import open_database
from jobs import finish_job, lock_shop, remove_waiting_jobs, still_mine, take_job, try_later
from visitors import count_question, make_visitor_tables

# online ai costs money, so there is limit for each day. 0 means no limit, like on my laptop
visitor_limit = int(os.environ.get("AI_VISITOR_LIMIT", "0"))
daily_limit = int(os.environ.get("AI_DAILY_LIMIT", "0"))

# ai must answer in this time. worker keeps job longer than that, so nobody takes job that is still running
seconds_for_answer = int(os.environ.get("SECONDS_FOR_ANSWER", "90"))
seconds_for_job = seconds_for_answer + int(os.environ.get("SPARE_SECONDS", "30"))

limit_reached = "The AI has answered enough questions for today. You can still choose the orders yourself."


def use_shop(database, visitor):
    # local means only until these changes are saved
    database.execute(sql.SQL("set local search_path to {}").format(sql.Identifier("shop_" + visitor)))


# visitor can not fix online ai, so real reason goes only to log
def explain(error):
    if isinstance(error, (APIConnectionError, APIStatusError)):
        if ask_ai.ai_is_online:
            return "The AI is busy. You can wait, or choose the orders yourself."
        if isinstance(error, NotFoundError):
            return "The AI model is missing. Run this in Terminal: ollama pull " + ask_ai.model_name
        return "The AI is not running. Open the Ollama app."
    return "Something went wrong with this payment. Choose the order yourself."


class Worker:
    def __init__(self):
        self.database = None
        # shop stays same while its jobs run, so it is read only one time
        self.shop = None
        self.shop_name = None

    def read_shop(self, job):
        shop_name = (job["visitor"], job["added_at"])
        if self.shop_name != shop_name:
            with self.database.transaction():
                use_shop(self.database, job["visitor"])
                self.shop = ask_ai.prepare_shop(self.database)
            self.shop_name = shop_name
        return self.shop

    # everything is saved together: answer and end of job. so there is never one without other
    def save(self, job, shop, payment, ai_words):
        with self.database.transaction():
            lock_shop(self.database, job["visitor"])
            if not still_mine(self.database, job):
                return "too late, other worker has this job"
            use_shop(self.database, job["visitor"])
            by_person = self.database.execute(
                "select 1 from results where payment_number = %s and found_by = 'person'", (job["payment_number"],)
            ).fetchone()
            # answer of person is never changed by ai
            if by_person is None:
                ask_ai.check_and_save(self.database, shop, payment, ai_words)
            finish_job(self.database, job)
        return "done"

    # does one job. gives none if there is nothing to do
    def work_once(self):
        if self.database is None:
            self.database = open_database()
        with self.database.transaction():
            job = take_job(self.database, seconds_for_job)
        if job is None:
            return None

        try:
            shop = self.read_shop(job)
            payment = None
            for one_payment in shop["left_over"]:
                if one_payment["payment_number"] == job["payment_number"]:
                    payment = one_payment
            if payment is None:
                # rules found its order in the meantime
                with self.database.transaction():
                    finish_job(self.database, job)
                return "done"
            if not count_question(self.database, job["visitor"], visitor_limit, daily_limit):
                with self.database.transaction():
                    try_later(self.database, job, limit_reached, give_up=True)
                    remove_waiting_jobs(self.database, job["visitor"])
                return "limit"
            # nothing in database is locked here, because ai needs seconds
            answer = ask_ai.ask_about_payment(shop, payment)
            return self.save(job, shop, payment, answer["ai_words"])
        except OperationalError:
            # database is gone, so job can not be given back. other worker takes it later
            raise
        except Exception as error:
            self.database.rollback()
            print("problem with", job["payment_number"], type(error).__name__, error)
            with self.database.transaction():
                return try_later(self.database, job, explain(error), give_up=isinstance(error, NotFoundError))

    def work(self, stop):
        while not stop.is_set():
            try:
                result = self.work_once()
            except OperationalError as error:
                print("database does not answer:", error)
                self.database = None
                result = None
                stop.wait(3)
            if result is None:
                # list is empty, look again soon
                stop.wait(1)
        if self.database is not None:
            self.database.close()


# starts workers, each one has own connection to database
def start_workers(how_many):
    # worker tries again by itself, so library of ai must not do it too
    ask_ai.ai = ask_ai.ai.with_options(timeout=seconds_for_answer, max_retries=0)
    stop = threading.Event()
    threads = []
    for number in range(how_many):
        thread = threading.Thread(target=Worker().work, args=(stop,), daemon=True)
        thread.start()
        threads.append(thread)
    return stop, threads


# this part runs only when this file is started directly, like: python worker.py 5
if __name__ == "__main__":
    how_many = 1
    if len(sys.argv) > 1:
        how_many = int(sys.argv[1])
    try:
        make_visitor_tables()
    except OperationalError:
        sys.exit("database is not running. open docker and start this first: docker compose up -d --wait database")

    stop, threads = start_workers(how_many)
    print(how_many, "workers wait for payments. press control and c to stop")
    # azure and docker send this signal before they stop program. workers finish payment they have now
    signal.signal(signal.SIGTERM, lambda number, frame: stop.set())
    signal.signal(signal.SIGINT, lambda number, frame: stop.set())
    for thread in threads:
        thread.join()
