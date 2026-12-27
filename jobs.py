import secrets

# list of payments that wait for ai. it is saved in database, so nothing is lost if app or worker stops.
#
# waiting   nobody works on it
# working   worker has it, but only until taken_until. if worker dies, other worker can take it after that
# done      answer is saved
# failed    ai did not answer after many tries, person must decide

most_tries = 5


def make_job_table(database):
    database.execute(
        """
        create table if not exists jobs (
            job_number bigint generated always as identity primary key,
            visitor text not null,
            payment_number text not null,
            state text not null default 'waiting',
            -- all jobs that were added together have same time
            added_at timestamptz not null default now(),
            try_after timestamptz not null default now(),
            tries integer not null default 0,
            -- new secret word each time job is taken, so old worker can not save late answer
            ticket text,
            taken_until timestamptz,
            last_problem text not null default '',
            -- same payment can not be in list two times
            unique (visitor, payment_number)
        )
        """
    )
    # without this database reads whole list each time worker looks for job
    database.execute(
        "create index if not exists open_jobs on jobs (job_number) where state in ('waiting', 'working')"
    )


# only one can change results of one shop at same time. others wait here some milliseconds.
# database opens lock again by itself when changes are saved
def lock_shop(database, visitor):
    database.execute("select pg_advisory_xact_lock(2, hashtext(%s))", (visitor,))


# puts all payments without result in list. gives how many
def add_jobs(database, visitor):
    return database.execute(
        """
        insert into public.jobs (visitor, payment_number)
        select %s, payment_number
        from payments
        where payment_number not in (select payment_number from results)
        order by payment_number
        on conflict (visitor, payment_number) do update
            set state = 'waiting', added_at = now(), try_after = now(), tries = 0, ticket = null, last_problem = ''
            where jobs.state in ('done', 'failed')
        """,
        (visitor,),
    ).rowcount


# stops work of one shop. payments that ai reads right now are finished
def remove_waiting_jobs(database, visitor):
    database.execute("delete from public.jobs where visitor = %s and state = 'waiting'", (visitor,))


def remove_jobs(database, visitor):
    database.execute("delete from public.jobs where visitor = %s", (visitor,))


# gives next job to one worker. skip locked means: if other worker takes this one right now, look at next one
def take_job(database, seconds_for_job):
    ticket = secrets.token_hex(8)
    row = database.execute(
        """
        update public.jobs
        set state = 'working', tries = tries + 1, ticket = %s, taken_until = now() + make_interval(secs => %s)
        where job_number = (
            select job_number from public.jobs
            where (state = 'waiting' and try_after <= now()) or (state = 'working' and taken_until < now())
            order by job_number
            limit 1
            for update skip locked
        )
        returning job_number, visitor, payment_number, added_at, tries
        """,
        (ticket, seconds_for_job),
    ).fetchone()
    if row is None:
        return None
    job_number, visitor, payment_number, added_at, tries = row
    return {
        "job_number": job_number, "visitor": visitor, "payment_number": payment_number,
        "added_at": added_at, "tries": tries, "ticket": ticket,
    }


# gives true if this worker still has job. if it was too slow, other worker has it now
def still_mine(database, job):
    row = database.execute(
        "select 1 from public.jobs where job_number = %s and ticket = %s and state = 'working' for update",
        (job["job_number"], job["ticket"]),
    ).fetchone()
    return row is not None


def finish_job(database, job):
    database.execute(
        "update public.jobs set state = 'done', last_problem = '' where job_number = %s and ticket = %s",
        (job["job_number"], job["ticket"]),
    )


# ai is maybe only busy, so job waits 2, 4, 8, 16 seconds and is tried again
def try_later(database, job, problem, give_up=False):
    state = "waiting"
    if give_up or job["tries"] >= most_tries:
        state = "failed"
    database.execute(
        """
        update public.jobs
        set state = %s, last_problem = %s, try_after = now() + make_interval(secs => %s)
        where job_number = %s and ticket = %s
        """,
        (state, problem, 2 ** job["tries"], job["job_number"], job["ticket"]),
    )
    return state


# page shows this to visitor
def read_jobs(database, visitor):
    rows = database.execute(
        "select state, payment_number, last_problem from public.jobs where visitor = %s order by job_number", (visitor,)
    ).fetchall()
    jobs = {"open": 0, "working": [], "failed": 0, "problem": ""}
    for state, payment_number, last_problem in rows:
        if state in ("waiting", "working"):
            jobs["open"] = jobs["open"] + 1
        if state == "working":
            jobs["working"].append(payment_number)
        if state == "failed":
            jobs["failed"] = jobs["failed"] + 1
        if last_problem != "":
            jobs["problem"] = last_problem
    return jobs
