from database import open_database

with open("rules.sql") as rules_file:
    rules = rules_file.read()

with open_database() as database:
    database.execute(rules)

    payment_count = database.execute("select count(*) from payments").fetchone()[0]
    matched = database.execute(
        "select payment_number, order_number, problem from results order by payment_number"
    ).fetchall()

    # payments that have no row in results yet
    left_over = database.execute(
        """
        select payment_number, payer, amount, note
        from payments
        where payment_number not in (select payment_number from results)
        order by payment_number
        """
    ).fetchall()

print("matched by rules:", len(matched), "out of", payment_count)
for payment_number, order_number, problem in matched:
    if problem != "none":
        print("  ", payment_number, "-> order", order_number, "  problem:", problem)

print()
print("rules do not understand these", len(left_over), "payments:")
for payment_number, payer, amount, note in left_over:
    print("  ", payment_number, " ", payer.ljust(14), str(amount).rjust(7), "  ", note)
