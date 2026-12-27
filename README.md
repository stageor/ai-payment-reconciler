# AI Payment Reconciler

[![test](https://github.com/stageor/ai-payment-reconciler/actions/workflows/test.yml/badge.svg)](https://github.com/stageor/ai-payment-reconciler/actions/workflows/test.yml)

A shop has a list of orders and a list of payments, and the two lists often do not match. Somebody paid twice, paid the wrong amount, or wrote only "hoodie dec" in the payment note. This project finds which payment belongs to which order, and which orders have a problem.

Simple rules in SQL match the easy payments. An AI model reads the messy ones. A small program checks every suggestion, and when it is not sure, it asks a person.

**[Open the app](https://payment-reconciler.nicerock-7ddcf843.canadacentral.azurecontainerapps.io)** | **[Play against it](https://stageor.github.io/ai-payment-reconciler/)** | **[System design](https://stageor.github.io/ai-payment-reconciler/design.html)** | **[What broke and how I fixed it](notes.md)**

<a href="https://stageor.github.io/ai-payment-reconciler/"><img src="docs/picture.png" width="760" alt="Nolan paid 38.80 euro and wrote only the word blanket. The AI suggested order 2045. The checks stopped it, because order 2046 fits just as well"></a>

*Nolan wrote only "blanket". The AI was sure, but two customers fit. The checks stopped the answer, so a person decides.*

The app asks the AI live. It sleeps when nobody uses it, so the first visit can take up to a minute. The page to play against shows saved answers. You can also run everything on your own computer, with no online AI, see [Run it](#run-it). All names, orders and payments are made up.

## In short

| What | Result |
|---|---|
| **Final exam, 47 new payments, three runs** | 43, 44 and 43 right, **0 wrong**, the rest goes to a person |
| **Same exam with the model of the online app** | 44, 44 and 44 right, 2, 2 and 1 wrong, no money went to a wrong order |
| **Simple rules alone** | 15 right |
| **Crash test, 300 payments** | 46 workers killed, 0 payments lost, 0 answers saved two times |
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

## Result

The final exam has 47 new payments with new customers, new items and new kinds of problems. It was saved on GitHub before the first run, and the question and the checks were not changed after it. I ran it three times, because the AI does not always give the same answer.

| Final exam, 47 payments | Right | Wrong | No answer |
|---|---|---|---|
| Simple rules, no AI | 15 | 0 | 32 |
| Rules and AI, no checks | 41, 42, 41 | 5, 4, 5 | 1, 1, 1 |
| **Rules, AI and checks** | **43, 44, 43** | **0, 0, 0** | 4, 3, 4 |

"No answer" means that a person has to look at the payment. Nobody can match 4 of the payments for sure. For example, "Peter" pays for a cap, and two customers called Peter ordered one. There, "not sure" counts as the right answer.

If the shop used only the simple rules, 27 customers who already sent money would get a reminder. With this tool it is 2 or 3, and a person sees these payments first.

On the practice data the tool gets 45 of 46, but I wrote the checks after seeing those mistakes. The exam is the honest number.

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

## How it works

1. `rules.sql` matches a payment when the order number, the amount and the name are all the same.
2. In a shop with more than 50 orders, `find_orders.py` picks up to 20 possible orders for each payment. Orders get points for each word they share with the payment, and a rare word gives more points. One letter counts too, so "Lena F" can find Lena Fischer. If the customer used another word for the item, `meaning.py` finds the closest item with a small AI model, so "knapsack" finds a backpack.
3. `ask_ai.py` sends the other payments to the AI, one by one. The AI suggests an order and says what the problem is.
4. `checks.py` checks every suggestion. Does the order exist? Is the amount right? Does the name fit? Was the order already paid? Does another order fit just as well? If something is wrong, the answer becomes "not sure" and a person looks at it.
5. A person decides about "not sure" payments in the app. The most likely orders come first, and the program counts the money. The AI can not change a choice of a person.

The program always counts the money again, because the AI once invented a payment of 5 euro to make the numbers fit.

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
| **Answers saved two times** | **0** |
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

## What it can not do

- All data is made up, by the same person who built the tool. Real bank data will be messier.
- In a big shop more payments go to a person, because the AI is more careful when it reads orders from the search.
- The app has no login. Each browser gets its own shop, and it is removed after a day.
- It needs about 6 to 10 seconds for each payment that the rules can not match.
- It does not see that an order was paid twice if the second payment has no order number. It says "not sure" there.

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

## Start the app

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

`visitors.py` gives each visitor an own shop, so two people can use the app together and never see each other's payments. Each shop is a separate schema in the same database.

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
