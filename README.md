# AI Payment Reconciler

A shop has a list of orders and a list of payments, and the two lists often do not match. Somebody paid twice, paid the wrong amount, or wrote only "hoodie dec" in the payment note. This project finds which payment belongs to which order, and which orders have a problem.

Simple rules in SQL match the easy payments. A free AI model on the laptop reads the messy ones.

All names, orders and payments are made up.

**Try it: [stageor.github.io/ai-payment-reconciler](https://stageor.github.io/ai-payment-reconciler/)**. Pick a payment, find its order yourself, and compare your answer with the tool.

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

## How it works

1. `rules.sql` matches a payment when the order number, the amount and the name are all the same.
2. `ask_ai.py` sends the other payments to the AI, one by one. The AI suggests an order and says what the problem is.
3. `checks.py` checks every suggestion. Does the order exist? Is the amount right? Does the name fit? Was the order already paid? Does another order fit just as well? If something is wrong, the answer becomes "not sure" and a person looks at it.

The program always counts the money again, because the AI once invented a payment of 5 euro to make the numbers fit.

## What it can not do

- All data is made up, by the same person who built the tool. Real bank data will be messier.
- All orders must fit into one question for the AI. About 50 orders are fine, but a bigger shop needs a step that picks the possible orders first.
- It needs about 6 seconds for each payment that the rules can not match.
- It does not see that an order was paid twice if the second payment has no order number. It says "not sure" there.

What broke while I was building it, and how I fixed it, is in [notes.md](notes.md).

## Run it

1. Install [Docker](https://www.docker.com/products/docker-desktop/) and [Ollama](https://ollama.com/download), and open both.
2. Get the free AI model, about 8 GB:

```
ollama pull gemma4:12b
```

3. Start everything with one command. It starts the database, makes the practice data, matches the payments and shows the marks:

```
docker compose run --rm --build tool
```

## Work on the code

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
.venv/bin/python ask_ai.py 4_not_sure exam_1
.venv/bin/python score.py exam
```

Run the tests. They need no AI and no database:

```
.venv/bin/python -m pytest
```
