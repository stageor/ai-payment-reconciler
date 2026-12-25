# AI Payment Reconciler

A shop has a list of orders and a list of payments, and the two lists often do not match. Somebody paid twice, paid the wrong amount, or wrote only "hoodie dec" in the payment note. This project finds which payment belongs to which order, and which orders have a problem.

Simple rules in SQL match the easy payments. A free AI model on the laptop reads the messy ones.

All names, orders and payments are made up.

**This project is still being built.**

## Where it is now

Practice data with 46 payments:

| | Right | Wrong | No answer |
|---|---|---|---|
| Simple rules, no AI | 20 | 0 | 26 |
| Rules and AI, no checks | 42 | 4 | 0 |
| Rules, AI and checks | 45 | 0 | 1 |

Nobody can match 4 of these payments for sure. For example, "Tom" pays for a chess set, and two customers called Tom ordered one. The only right answer there is "not sure". So a person has to look at 5 of the 46 payments: these 4 and one more.

The checks were written after seeing the mistakes in this practice data, so these numbers look better than they should. A final exam with new payments comes next.

## How it works

1. `rules.sql` matches a payment when the order number, the amount and the name are all the same.
2. `ask_ai.py` sends the other payments to the AI, one by one. The AI suggests an order and says what the problem is.
3. `checks.py` checks every suggestion. Does the order exist? Is the amount right? Does the name fit? Was the order already paid? Does another order fit just as well? If something is wrong, the answer becomes "not sure" and a person looks at it.

The program always counts the money again, because the AI once invented a payment of 5 euro to make the numbers fit.

## Run it

1. Install [Docker](https://www.docker.com/products/docker-desktop/) and open it.
2. Start the database:

```
docker compose up -d --wait
```

3. Install the libraries:

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

4. Make the data, load it and match the payments:

```
.venv/bin/python make_data.py
.venv/bin/python load_data.py
.venv/bin/python match_payments.py
```

5. Install [Ollama](https://ollama.com/download), open it and get the free model:

```
ollama pull gemma4:12b
```

6. Let the AI read the other payments, then see the marks:

```
.venv/bin/python ask_ai.py
.venv/bin/python score.py
```

7. Run the tests. They need no AI and no database:

```
.venv/bin/python -m pytest
```
