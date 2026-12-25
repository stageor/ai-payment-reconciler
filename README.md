# AI Payment Reconciler

A shop has a list of orders and a list of payments, and the two lists often do not match. Somebody paid twice, paid the wrong amount, or wrote only "hoodie dec" in the payment note. This project finds which payment belongs to which order, and which orders have a problem.

Simple rules in SQL match the easy payments. A free AI model on the laptop reads the messy ones.

All names, orders and payments are made up.

**This project is still being built.**

## Where it is now

| Practice data | Matched |
|---|---|
| Simple rules, no AI | 20 of 42 payments |

## Run it

1. Install [Docker](https://www.docker.com/products/docker-desktop/) and open it.
2. Start the database:

```
docker compose up -d --wait
```

3. Install the library:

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
