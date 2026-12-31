# AI Payment Reconciler

[![test](https://github.com/stageor/ai-payment-reconciler/actions/workflows/test.yml/badge.svg)](https://github.com/stageor/ai-payment-reconciler/actions/workflows/test.yml)

A shop has a list of orders and a list of payments, and the two lists often do not match. Somebody paid twice, paid the wrong amount, or wrote only "hoodie dec" in the payment note. This project finds which payment belongs to which order, and which orders have a problem.

Simple rules in SQL match the easy payments. An AI model reads the messy ones. A small program checks every suggestion, and when it is not sure, it asks a person.

**[Open the app](https://payment-reconciler.nicerock-7ddcf843.canadacentral.azurecontainerapps.io)** | **[Play against it](https://stageor.github.io/ai-payment-reconciler/)** | **[System design](https://stageor.github.io/ai-payment-reconciler/design.html)** | **[What broke and how I fixed it](notes.md)**

<a href="https://stageor.github.io/ai-payment-reconciler/"><img src="docs/picture.png" width="760" alt="Nolan paid 38.80 euro and wrote only the word blanket. The AI suggested order 2045. The checks stopped it, because order 2046 fits just as well"></a>

*Nolan wrote only "blanket". The AI was sure, but two customers fit. The checks stopped the answer, so a person decides.*

The app asks the AI live. It sleeps when nobody uses it, so the first visit can take up to a minute. The page to play against shows saved answers. You can also run everything on your own computer, with no online AI, see [Run it](#run-it). All names, orders and payments are made up.

| | |
|---|---|
| **The project** | [In short](#in-short) · [The problem in plain words](#the-problem-in-plain-words) · [How it works](#how-it-works) · [Result](#result) · [Real answers from the exam](#real-answers-from-the-exam) · [When something breaks](#when-something-breaks) |
| **Thinking behind it** | [Why it is built this way](#why-it-is-built-this-way) · [What I learned](#what-i-learned) · [Limits](#limits) · [What comes next](#what-comes-next) · [Where this could be used](#where-this-could-be-used) |
| **Try it and look inside** | [Run it](#run-it) · [Under the hood](#under-the-hood) · [What the tests check](#what-the-tests-check) |

## In short

| What | Result |
|---|---|
| **Final exam, 47 new payments, three runs** | 43, 44 and 43 right, **0 wrong**, the rest goes to a person |
| **Same exam with the model of the online app** | 44, 44 and 44 right, 2, 2 and 1 wrong, no money went to a wrong order |
| **Simple rules alone** | 15 right |
| **Crash test, 300 payments** | 46 workers killed, 0 payments lost, 0 answers saved twice |
| **Tests** | 57, and they run on GitHub after every push |

### Built with

| Tool | What it does here |
|---|---|
| Python | the whole program |
| FastAPI | the server of the app |
| PostgreSQL | orders, payments, and the list of work for the workers |
| SQL | the rules for the easy payments |
| gemma4:12b | the AI model on my laptop |
| Ollama | runs this model on a laptop, free |
| Docker | starts the database and packs the app |
| GitHub Actions | runs the tests and builds the image |
| Azure Container Apps | runs the app online |

## The problem in plain words

When a customer pays an order by bank transfer, the shop sees only three things: a name, an amount and a short note. Somebody must decide which order this money belongs to. If everybody wrote the right order number and paid the right amount, a simple rule could do it. People do not.

Here are four kinds of payments from the practice and exam data:

| What the customer did | Why it is difficult | Who solves it |
|---|---|---|
| Right order number, right amount, right name | It is not | The rule in SQL |
| Wrote order 1062, but the order is 1026 | Order 1062 does not exist | The AI, it looks at name, amount and item too |
| Paid 17.50 euro with the note "rest of hoodie" | No order costs 17.50. It is the second half of an older payment | The AI, it can see the other payments |
| Wrote only "blanket" | Two customers ordered one, and both fit | A person |

A wrong match costs more than no match. If the money goes to the wrong order, one customer gets a reminder for something already paid, and the other gets goods for free. So the tool is built to say "I am not sure" instead of guessing.

### Three helpers, each does what it is good at

- **Rules** are fast and always give the same answer. They take the easy payments.
- **The AI** can read messy words. It only suggests, it never decides alone and it never counts money.
- **The checks** are normal code. They look for a reason to say no to each suggestion.

## How it works

Follow one payment. Nolan paid 38.80 euro and wrote only the word "blanket".

- **The rules look first.** There is no order number in the note, so they cannot match it and pass it on.
- **The AI reads it.** It finds an order for a blanket, number 2045, and suggests it. It sounds sure.
- **The checks try to break the suggestion.** Order 2045 exists and fits. But order 2046 fits just as well. So nobody can know which one Nolan meant.
- **The answer becomes "not sure".** The payment goes to a person, together with the most likely orders. The person can ask Nolan, and no money is in the wrong place.

<details>
<summary><b>The same steps in the code</b></summary>

1. `rules.sql` matches a payment when the order number, the amount and the name are all the same.
2. In a shop with more than 50 orders, `find_orders.py` picks up to 20 possible orders for each payment. Orders get points for each word they share with the payment, and a rare word gives more points. One letter counts too, so "Lena F" can find Lena Fischer. If the customer used another word for the item, `meaning.py` finds the closest item with a small AI model, so "knapsack" finds a backpack.
3. `ask_ai.py` sends the other payments to the AI, one by one. The AI suggests an order and says what the problem is.
4. `checks.py` checks every suggestion. Does the order exist? Is the amount right? Does the name fit? Was the order already paid? Does another order fit just as well? If something is wrong, the answer becomes "not sure" and a person looks at it.
5. A person decides about "not sure" payments in the app. The most likely orders come first, and the program counts the money. The AI cannot change what a person has decided.

</details>

The program always counts the money again, because the AI once invented a payment of 5 euro to make the numbers fit.

## Result

The final exam has 47 new payments with new customers, new items and new kinds of problems. It was saved on GitHub before the first run, and the question and the checks were not changed after it. I ran it three times, because the AI does not always give the same answer.

| Final exam, 47 payments | Right | Wrong | No answer |
|---|---|---|---|
| Simple rules, no AI | 15 | 0 | 32 |
| Rules and AI, no checks | 41, 42, 41 | 5, 4, 5 | 1, 1, 1 |
| **Rules, AI and checks** | **43, 44, 43** | **0, 0, 0** | 4, 3, 4 |

"No answer" means that a person has to look at the payment. Nobody can match 4 of the payments with certainty. For example, "Peter" pays for a cap, and two customers called Peter ordered one. There, "not sure" counts as the right answer.

If the shop used only the simple rules, 27 customers who already sent money would get a reminder. With this tool it is 2 or 3, and a person sees these payments first.

On the practice data the tool gets 45 of 46, but I wrote the checks after seeing those mistakes. The exam is the honest number.

### What these numbers mean

- **The checks did not make the AI smarter. They stopped it from doing damage.** Without them the AI had 4 or 5 wrong answers in each run. With them it had 0, and the doubtful payments went to a person.
- **Asking the AI to be careful was not enough.** I told it that a wrong match is worse than no match, and it still guessed. Once it matched a payment from Anna Weber to an order from Diego Lopez and said that the name fits. A small program catches this every time.
- **The exam is made up, and it is small.** 47 payments are enough to compare the ways with each other. They are not enough to promise the same result for a real shop.

<details>
<summary><b>Which model runs online? I tested two</b></summary>

The gemma model runs on my laptop, so the online app needs another one. I tried two models on Microsoft Azure with the practice payments, chose one, saved the choice on GitHub, and only then ran the final exam three times. The question and the checks stayed the same.

| Practice, 46 payments | Right | Wrong | No answer |
|---|---|---|---|
| gemma4:12b on my laptop | 45 | 0 | 1 |
| Llama-3.3-70B online | 40 | 0 | 6 |
| gpt-oss-120b online | 44 | 1 | 1 |

| Final exam, 47 payments | Right | Wrong | No answer |
|---|---|---|---|
| gemma4:12b on my laptop | 43, 44, 43 | 0, 0, 0 | 4, 3, 4 |
| **gpt-oss-120b online** | **44, 44, 44** | **2, 2, 1** | 1, 1, 2 |

All wrong answers of the online model are the same mistake: it finds the right order, but says "part payment" when the customer sent the wrong amount. So no money went to a wrong order. On the same two payments the model on my laptop got one right, and the checks stopped its other answer.

</details>

<details>
<summary><b>Does search help? It made a small shop worse</b></summary>

A big shop has too many orders for one question. So I added a search that picks up to 20 possible orders for each payment, and the AI reads only those (this is called retrieval, or RAG). Then I ran the same final exam again, three times. The code was saved on GitHub before the first run.

| Final exam, 47 payments | Right | Wrong | No answer |
|---|---|---|---|
| AI reads all orders | 43, 44, 43 | 0, 0, 0 | 4, 3, 4 |
| AI reads only orders from search | 38, 37, 37 | 3, 3, 3 | 6, 7, 7 |

**Search made it worse in a small shop.** The search did not lose any right order, but the AI answered worse with the shorter question. The three wrong answers all said "no order", so no money went to a wrong order.

That is why the tool uses search only when a shop has more than 50 orders. I tested this with the practice payments inside a made-up shop with 5,000 orders:

| Shop with 5,000 orders, 46 practice payments | Right | Wrong | No answer |
|---|---|---|---|
| Simple rules, no AI | 20 | 0 | 26 |
| Rules, search, AI and checks | 38 | 1 | 7 |

This is one run on practice data, which I also used to build the search. So it shows that the tool works in a big shop, but it is not an exam.

</details>

## Real answers from the exam

These payments are from the first exam run. They show better than any score what the checks do.

| Payment | What the AI said | What the checks said | What happened |
|---|---|---|---|
| Nolan, 38.80 euro, "blanket" | Order 2045, all fine | Order 2046 fits too | A person decides. Right, nobody can know this one |
| Peter, 12.60 euro, "cap" | Order 2048, all fine | Order 2047 fits too | A person decides. Right, two customers are called Peter |
| Rohan Gupta, 53.40 euro, "order 2039" | "matches order 2039 exactly in name, amount, and item" | The money does not fit. The order costs 54.90 | A person decides. The AI did not see that 1.50 euro is missing |
| Burke Declan, 128.00 euro, "for the jacket" | Order 2038, all fine | Order 2038 is already paid | A person decides. He paid the same order twice |
| Hannah Schmidt, 83.70 euro, "order 2042" | Order 2024, wrong amount | The amount is exactly right, so "wrong amount" cannot be true | A person decides. The AI found the right order, but named a problem that is not there |

The last row shows the price of being careful. The order was right, and a person has to look at it anyway. I accept this, because one more look costs a minute and a wrong match can cost a customer.

In the three exam runs the AI answered 32 payments each time. One answer took about 6 to 7 seconds on average on my laptop.

## When something breaks

**[See the design with a picture and the reason for each choice](https://stageor.github.io/ai-payment-reconciler/design.html)**

```mermaid
flowchart LR
    A[Browser] -->|puts payments in list| B[App]
    B --> C[(Database with list)]
    C -->|gives one payment| D[Workers]
    D -->|asks| E[AI]
    D -->|checks and saves answer| C
```

The list of payments is in the database. If a worker dies, another one gets its payment after 120 seconds.

I tested this with 300 payments and a pretend AI. Every second one of 5 workers was killed without warning:

| Crash test | |
|---|---|
| Workers killed | 46 |
| **Payments lost** | **0** |
| **Answers saved twice** | **0** |
| Questions asked again | 35 |

The pretend AI needs half a second for each payment. A real AI is slower and has a limit for each minute, so this shows only that the list is not the slow part:

| Workers | Seconds | Payments in one minute |
|---|---|---|
| 1 | 154.9 | 116 |
| 5 | 31.1 | 578 |
| 10 | 15.5 | 1,164 |
| 20 | 7.5 | 2,391 |

<details>
<summary><b>Run the crash test and the speed test</b></summary>

Run both tests:

```
.venv/bin/python heavy_tests.py crash
.venv/bin/python heavy_tests.py speed
```

</details>

## Why it is built this way

| Choice | Reason | What I left out |
|---|---|---|
| Rules first, AI second | Rules are fast, free and always give the same answer. In the practice data they take 20 of 46 payments | Asking the AI about everything |
| The AI suggests, normal code decides | The AI once matched two different people and said that the name fits | Trusting the AI when it sounds sure |
| "Not sure" is a real answer | A wrong match is found late or never | Always giving an answer |
| The list of jobs is in PostgreSQL | The answer and the end of the job can be saved together, and there is one program less to run | Redis or another extra program |
| Each visitor has its own schema | The old SQL did not have to change at all | A visitor column in every table |
| Search only for more than 50 orders | The exam showed that search makes a small shop worse | Using search because everybody does it |
| The exam is on GitHub before the first run | Nobody can say that I changed something afterwards | Showing only the practice score |

## What I learned

- **Never let the AI count money.** It once said that a customer had paid 5 euro before, to make the numbers fit. That payment did not exist. Since then, the program counts and the AI only reads words.
- **When the AI is wrong, first look at what it was given.** It could not understand "rest of hoodie" because I had not shown it the other payments. With them, it got the answer.
- **A result that is too good needs a second look.** My first search found the right order every time. The reason was a mistake in my test: when two orders had the same points, the smaller number came first, and all right orders had small numbers.
- **More technology is not always better.** Search made the small shop worse, and the much bigger Llama model got fewer payments right than the small one on my laptop. I measured both before I decided.
- **A test must be able to fail.** I removed the rule that takes work back from dead workers, and the crash test found 33 lost payments. Only then did I trust its 0.

The full story, with every step, is in [notes.md](notes.md).

## Limits

- All data is made up, by the same person who built the tool. Real bank data will be messier.
- In a big shop more payments go to a person, because the AI is more careful when it reads orders from the search.
- The app has no login. Each browser gets its own shop, which is removed after a day.
- It needs about 6 to 10 seconds for each payment that the rules cannot match.
- It does not see that an order was paid twice if the second payment has no order number. It says "not sure" there.

## What comes next

- Put the version with the list of jobs and the workers online. The online demo still runs the older one.
- See that an order was paid twice, also when the second payment has no order number.
- Add a login, so that a real shop could use it.
- Test it with messy payments that somebody else wrote. So far, I made all of them.

## Where this could be used

- **Online shops that take bank transfers.** This is the case that the project is built for.
- **Clubs, schools and landlords.** They also wait for many small payments, and people forget to write what the payment is for.
- **An accounts team at the end of the month.** The easy payments are already done, so people can spend their time on the few that need a phone call.

In each case the important number is not how many payments the tool matches. It is how many it matches wrongly, because those are the ones that nobody looks at again.

## Run it

1. Install [Docker](https://www.docker.com/products/docker-desktop/) and [Ollama](https://ollama.com/download), and open both.
2. Get the free AI model, about 8 GB. The second one is small, about 620 MB, and only a big shop needs it:

```
ollama pull gemma4:12b
ollama pull embeddinggemma
```

3. Start everything with one command. It starts the database, makes the practice data, matches the payments and shows the marks:

```
docker compose run --rm --build tool
```

### Start the app

Only the database runs in Docker here:

```
docker compose up -d --wait database
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/fastapi run app.py --host 127.0.0.1
```

Then open http://127.0.0.1:8000. First match the easy payments, then ask the AI, then decide about the rest.

`app.py` is the server, made with FastAPI. `web/index.html` is the page. When you press the button, all payments go into a list in the database (`jobs.py`). Workers (`worker.py`) take them from the list, ask the AI and save the answers. The page only looks every second, so you can close it and the work goes on.

The app starts two workers itself. More workers can run as their own program:

```
.venv/bin/python worker.py 5
```

`visitors.py` gives each visitor their own shop, so two people can use the app together and never see each other's payments. Each shop is a separate schema in the same database.

<details>
<summary><b>Settings for running it online</b></summary>

These settings are for running it online. Without them the app uses the AI on your computer, with no limit:

| Setting | What it does |
|---|---|
| `AI_ADDRESS` | Address of the AI |
| `AI_MODEL` | Name of the model |
| `AI_KEY` | Key for the AI |
| `DATABASE_HOST` | Address of the database |
| `DATABASE_PORT` | Port of the database |
| `DATABASE_PASSWORD` | Password of the database, turns on encryption too |
| `AI_VISITOR_LIMIT` | Most questions for one visitor in a day |
| `AI_DAILY_LIMIT` | Most questions for all visitors in a day |
| `WORKERS_IN_APP` | How many workers the app starts itself, normally 2 |
| `SECONDS_FOR_ANSWER` | How long a worker waits for the AI, normally 90 |

</details>

<details>
<summary><b>How it runs online</b></summary>

The online demo still runs the version without the list of jobs and the workers. There, the page must stay open while the AI works.

| Part | Where |
|---|---|
| App | Azure Container Apps |
| Database | Azure Database for PostgreSQL |
| AI | gpt-oss-120b in Microsoft Foundry |
| Image of the app | GitHub Container Registry |

After every push GitHub runs all tests. Only if they pass, it packs the app into a new image. Key and password are not in the image, Azure gives them to the app as secrets. Each visitor can ask the AI 60 questions in a day, and all visitors together 500.

</details>

<details>
<summary><b>Work on the code, run the exam and the tests</b></summary>

Only the database runs in Docker here:

```
docker compose up -d --wait database
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python make_data.py
.venv/bin/python load_data.py
.venv/bin/python match_payments.py
.venv/bin/python ask_ai.py
.venv/bin/python score.py
```

Run the exam:

```
.venv/bin/python load_data.py exam
.venv/bin/python match_payments.py
.venv/bin/python ask_ai.py exam_1
.venv/bin/python score.py exam
```

Run the shop with 5,000 orders:

```
.venv/bin/python load_data.py big
.venv/bin/python match_payments.py
.venv/bin/python ask_ai.py big_shop
.venv/bin/python score.py big
```

Check only the search:

```
.venv/bin/python score_search.py
.venv/bin/python score_meaning.py
```

Run the tests. They need no AI. The tests of the app need the database, and they fill the shop again:

```
.venv/bin/python -m pytest
```

</details>

<details>
<summary><b>What each file does</b></summary>

| File | What it does |
|---|---|
| `rules.sql` | Matches the easy payments |
| `ask_ai.py` | Writes the question, asks the AI and reads its answer |
| `checks.py` | Looks for a reason to say no to each answer |
| `find_orders.py`, `meaning.py` | Find possible orders in a big shop, by word and by meaning |
| `app.py`, `web/index.html` | The server and the page |
| `jobs.py`, `worker.py` | The list of payments and the workers that take them |
| `visitors.py` | Gives each visitor their own shop and counts the questions |
| `tables.sql`, `database.py`, `load_data.py` | Make the tables, open the database and fill it |
| `match_payments.py` | Runs the rules in the terminal and shows what is left |
| `make_data.py`, `make_exam.py`, `make_big_shop.py` | Make the practice data, the exam and the shop with 5,000 orders |
| `score.py`, `score_search.py`, `score_meaning.py` | Compare the results with the right answers |
| `heavy_tests.py`, `pretend_ai.py` | Crash test and speed test, with a pretend AI |
| `questions/` | Every version of the question to the AI |
| `ai_answers/` | Every answer of the AI, word for word |
| `data/` | Orders, payments and right answers |
| `docs/` | The page to play against and the page about the design |
| `notes.md` | What broke and how I fixed it, 20 stories |

</details>

## Under the hood

This part is for people who want to read the code. It describes the code in this repository. The online demo still runs the version before the list and the workers.

<details>
<summary><b>The tables</b></summary>

```mermaid
erDiagram
    ORDERS ||--o{ RESULTS : "is paid by"
    PAYMENTS ||--o{ RESULTS : "gets"
    VISITORS ||--o{ JOBS : "has"
    ORDERS {
        integer order_number PK
        text customer
        text item
        integer quantity
        numeric amount
        date order_date
    }
    PAYMENTS {
        text payment_number PK
        text payer
        numeric amount
        text note
        date paid_date
    }
    RESULTS {
        text payment_number FK
        integer order_number FK
        text problem
        text found_by
        text why
    }
    JOBS {
        bigint job_number PK
        text visitor
        text payment_number
        text state
        integer tries
        text ticket
        timestamptz taken_until
    }
    VISITORS {
        text visitor PK
        timestamptz last_seen
    }
```

- **Money is `numeric(10, 2)`,** never a float, so a cent cannot get lost in rounding.
- **One payment can have two rows in `results`,** because a customer can pay two orders together.
- **The database refuses the same answer twice.** There is a unique rule on payment and order. Even if my program has a mistake, the table stays right.
- **`why` says why a person must look.** The page shows this text next to the payment.

</details>

<details>
<summary><b>The checks, in order</b></summary>

`checks.py` stops at the first problem and gives back the reason. An empty reason means the answer is fine.

| Question | Reason that a person reads |
|---|---|
| Does the AI itself doubt? | ai is not sure |
| Is the answer complete, with an allowed word for the problem? | answer is not complete |
| It says "no order". Is there an unpaid order with the same name and amount? | order 2012 has same name and amount |
| Does the order exist? | order 1062 does not exist |
| Is a part of the customer's name in the payment? | name does not fit |
| Is the order paid already? | order 2038 is already paid |
| Does the money fit the problem that the AI named? | money does not fit |
| Is there another unpaid order that fits just as well? | order 2046 fits too |

For the last question the program counts clues. A clue is a word of the order (name, item or number) that is also in the payment. If another order with the same amount has as many clues, nobody can know the right one.

</details>

<details>
<summary><b>The life of one payment in the list</b></summary>

```mermaid
stateDiagram-v2
    [*] --> waiting
    waiting --> working: a worker takes it
    working --> done: answer checked and saved
    working --> waiting: AI is busy, wait 2, 4, 8, 16 seconds
    working --> failed: 5 tries, a person decides
    done --> [*]
    failed --> [*]
```

If a worker dies, the payment stays in `working`, and another worker takes it after 120 seconds.

Several workers read the same list at the same time. This is the part of the project where most can go wrong, so each danger has its own answer in `jobs.py` and `worker.py`:

| Danger | What stops it |
|---|---|
| Two workers take the same payment | `for update skip locked`. A worker skips the rows that another one holds |
| Two workers give the same order to two payments | Only one worker at a time can save in one shop, and it reads the paid orders again just before saving |
| A worker dies in the middle | It holds the payment only for 120 seconds. After that, another one can take it |
| A slow worker comes back and saves too late | Each time a payment is taken it gets a new secret word (`ticket`). The old word does not work any more |
| The answer is saved, but the end of the job is not | Both are saved in one transaction, so there is never one without the other |
| A person decides while the AI still thinks | The worker looks first if a person was faster, and then changes nothing |

This is how a worker takes the next payment:

```sql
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
```

Nothing in the database is locked while the AI thinks, because that takes seconds.

</details>

<details>
<summary><b>The question to the AI</b></summary>

The question is a text file in `questions/`, not a line hidden in the code. So every version is on GitHub, and I can compare them. The AI gets:

- all orders of the shop, with a note if an order is paid already,
- all payments that still wait, so it can see the second half of an order,
- the one payment that it must answer now,
- three rules, for example that a wrong match is worse than no match.

It must answer in exactly three lines: `reason`, `orders` and `problem`. The program reads only the last two. The temperature is 0, so the same question should get the same answer. An answer that never ends is cut off.

</details>

<details>
<summary><b>The server</b></summary>

`app.py` has eight addresses. FastAPI also makes a page with all of them, at `/docs`.

| Address | What it does |
|---|---|
| `GET /` | the page |
| `GET /shop` | all payments, their results and the state of the list |
| `POST /match` | runs the SQL rules |
| `POST /ask-ai` | puts all open payments in the list and answers at once |
| `POST /stop` | takes the waiting payments out of the list |
| `GET /possible-orders/{payment_number}` | all orders for one payment, most likely ones first |
| `POST /choose/{payment_number}` | saves the choice of a person |
| `POST /start-again` | fills the shop with fresh data |

</details>

<details>
<summary><b>Safety in the online app</b></summary>

- **Every visitor has their own shop.** A cookie remembers which one. JavaScript cannot read this cookie, and the program accepts only names that it could have made itself.
- **Old shops go away.** A shop is removed after 24 hours, and there are never more than about 300.
- **There is a limit for the AI.** A question is counted before the AI gets it. If it were counted after the answer, many people could ask at the same moment and pass the limit.
- **Text from a customer never becomes a database command.** All values go to the database separately from the SQL.
- **Errors stay in the log.** A visitor reads only a simple sentence, for example "The AI is busy."

</details>

## What the tests check

<details>
<summary><b>See the tests</b></summary>

57 tests run after every push, on a new and empty database. They need no AI, because a pretend one gives the answers.

| File | Tests | Examples |
|---|---|---|
| `test_app.py` | 19 | Two visitors never see each other's payments. A person cannot choose an order that does not exist. The app goes on without the AI when the limit is reached |
| `test_checks.py` | 17 | An invented order is not used. Two customers called Tom give "not sure". A broken answer is not used |
| `test_jobs.py` | 11 | Many workers do each payment once. A dead worker loses nothing. A late answer of a slow worker is not saved |
| `test_find_orders.py` | 5 | A rare name wins over a common item. "Lena F" finds Lena Fischer |
| `test_meaning.py` | 5 | The closest item is picked, and nothing is picked when all are far away |

The crash test is separate, because it takes longer. It kills real programs, not pretend ones.

</details>

<details>
<summary><b>Words used here</b></summary>

| Word | What it means |
|---|---|
| Reconcile | Find out which payment belongs to which order |
| Worker | A program that takes one payment from the list, finishes it and takes the next one |
| Transaction | Several changes in a database that are saved together, or not at all |
| Schema | Like a separate folder inside a database |
| Retrieval, RAG | First search for the right pieces of text, then give only those to the AI |
| Embedding | A list of numbers that stands for the meaning of a text. Similar meaning, similar numbers |

</details>

