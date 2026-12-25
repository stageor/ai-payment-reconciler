import csv
import sys

from database import open_database

# word after load_data.py says which data to use
data_name = "practice"
if len(sys.argv) > 1:
    data_name = sys.argv[1]

with open("tables.sql") as tables_file:
    make_tables = tables_file.read()

# if something goes wrong in middle, nothing is saved
with open_database() as database:
    database.execute(make_tables)

    with open("data/" + data_name + "_orders.csv") as orders_file:
        for order in csv.DictReader(orders_file):
            # %s keeps text from file as text, it can never become sql command
            database.execute(
                "insert into orders values (%s, %s, %s, %s, %s, %s)",
                [order["order_number"], order["customer"], order["item"], order["quantity"], order["amount"], order["order_date"]],
            )

    with open("data/" + data_name + "_payments.csv") as payments_file:
        for payment in csv.DictReader(payments_file):
            database.execute(
                "insert into payments values (%s, %s, %s, %s, %s)",
                [payment["payment_number"], payment["payer"], payment["amount"], payment["note"], payment["paid_date"]],
            )

    order_count, order_money = database.execute("select count(*), sum(amount) from orders").fetchone()
    payment_count, payment_money = database.execute("select count(*), sum(amount) from payments").fetchone()

print("orders:  ", order_count, " together", order_money, "euro")
print("payments:", payment_count, " together", payment_money, "euro")
print("difference:", payment_money - order_money, "euro")
