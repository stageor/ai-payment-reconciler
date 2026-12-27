import re
import secrets
from contextlib import contextmanager

from psycopg import sql

from database import open_database
from jobs import make_job_table, remove_jobs
from load_data import fill_shop

data_name = "practice"

# old shops are removed, so database stays small
hours_to_keep = 24
most_shops = 300


def make_visitor_tables():
    with open_database() as database:
        database.execute(
            """
            create table if not exists visitors (
                visitor text primary key,
                last_seen timestamptz not null default now()
            )
            """
        )
        database.execute(
            """
            create table if not exists ai_questions (
                day date not null,
                visitor text not null,
                questions integer not null,
                primary key (day, visitor)
            )
            """
        )
        make_job_table(database)


# cookie comes from browser, so it can be anything. only name that i could have made is accepted
def is_good_name(visitor):
    return visitor is not None and re.fullmatch("[0-9a-f]{32}", visitor) is not None


def make_name():
    return secrets.token_hex(16)


def remove_old_shops(database):
    old_visitors = database.execute(
        """
        delete from public.visitors
        where visitor in (
            select visitor from public.visitors
            where last_seen < now() - make_interval(hours => %s)
                or visitor in (select visitor from public.visitors order by last_seen desc offset %s)
            for update skip locked
        )
        returning visitor
        """,
        (hours_to_keep, most_shops),
    ).fetchall()
    for (visitor,) in old_visitors:
        remove_jobs(database, visitor)
        database.execute(sql.SQL("drop schema if exists {} cascade").format(sql.Identifier("shop_" + visitor)))


# each visitor has own schema, it is like own folder inside database.
# search_path says which folder to use, so all other sql stays same
@contextmanager
def open_shop(visitor):
    schema = sql.Identifier("shop_" + visitor)
    with open_database() as database:
        is_new = database.execute(
            """
            insert into public.visitors (visitor) values (%s)
            on conflict (visitor) do update set last_seen = now()
            returning xmax = 0
            """,
            (visitor,),
        ).fetchone()[0]
        if is_new:
            remove_old_shops(database)
            database.execute(sql.SQL("create schema {}").format(schema))
        database.execute(sql.SQL("set search_path to {}").format(schema))
        if is_new:
            fill_shop(database, data_name)
        database.commit()
        yield database


# counts question before ai gets it. gives false if limit is reached, 0 means no limit
def count_question(database, visitor, visitor_limit, daily_limit):
    # only one visitor can count at same time, so limit can not be passed by accident
    database.execute("select pg_advisory_xact_lock(1)")
    by_visitor, by_all = database.execute(
        """
        select coalesce(sum(questions) filter (where visitor = %s), 0), coalesce(sum(questions), 0)
        from public.ai_questions
        where day = current_date
        """,
        (visitor,),
    ).fetchone()
    allowed = (visitor_limit == 0 or by_visitor < visitor_limit) and (daily_limit == 0 or by_all < daily_limit)
    if allowed:
        database.execute(
            """
            insert into public.ai_questions values (current_date, %s, 1)
            on conflict (day, visitor) do update set questions = ai_questions.questions + 1
            """,
            (visitor,),
        )
    # saved now, so nobody else waits while ai is thinking
    database.commit()
    return allowed
