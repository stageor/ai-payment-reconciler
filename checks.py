# ai only suggests answer. this file checks facts, because ai can invent them

allowed_problems = ["none", "part payment", "paid twice", "wrong amount", "no order"]


def get_words(text):
    return text.lower().replace(",", " ").replace("#", " ").split()


def name_fits(payment, order):
    payment_words = get_words(payment["payer"] + " " + payment["note"])
    for word in get_words(order["customer"]):
        if word in payment_words:
            return True
    return False


# more words of order are in payment, better it fits
def count_clues(payment, order_number, order):
    payment_words = get_words(payment["payer"] + " " + payment["note"])
    clues = 0
    for word in get_words(order["customer"] + " " + order["item"] + " " + str(order_number)):
        if word in payment_words:
            clues = clues + 1
    return clues


def money_fits(problem, amount, order_total):
    if problem == "none" or problem == "paid twice":
        return amount == order_total
    if problem == "part payment":
        return amount < order_total
    return amount != order_total


# finds unpaid orders that have same amount as payment
def find_same_amount(payment, orders, paid_orders):
    same_amount = []
    for order_number in orders:
        if orders[order_number]["amount"] == payment["amount"] and order_number not in paid_orders:
            same_amount.append(order_number)
    return same_amount


# gives empty text if answer is fine, or says why person must check it
def check_answer(order_numbers, problem, payment, orders, paid_orders):
    if problem == "not sure":
        return "ai is not sure"

    if problem not in allowed_problems:
        return "answer is not complete"

    same_amount = find_same_amount(payment, orders, paid_orders)

    if problem == "no order":
        for order_number in same_amount:
            if name_fits(payment, orders[order_number]):
                return "order " + str(order_number) + " has same name and amount"
        return ""

    if len(order_numbers) == 0:
        return "answer is not complete"

    order_total = 0
    for order_number in order_numbers:
        if order_number not in orders:
            return "order " + str(order_number) + " does not exist"
        if not name_fits(payment, orders[order_number]):
            return "name does not fit"
        if problem == "none" and order_number in paid_orders:
            return "order " + str(order_number) + " is already paid"
        if problem == "paid twice" and order_number not in paid_orders:
            return "order " + str(order_number) + " is not paid yet"
        order_total = order_total + orders[order_number]["amount"]

    if not money_fits(problem, payment["amount"], order_total):
        return "money does not fit"

    # other order can fit just as good, then nobody can know right one
    if problem == "none" and len(order_numbers) == 1:
        chosen = order_numbers[0]
        chosen_clues = count_clues(payment, chosen, orders[chosen])
        for order_number in same_amount:
            if order_number != chosen and count_clues(payment, order_number, orders[order_number]) >= chosen_clues:
                return "order " + str(order_number) + " fits too"

    return ""


# ai can find right order and still say not sure. facts can clear this up:
# whole name of customer is in payment, and all other checks are fine
def is_clear_match(order_numbers, payment, orders, paid_orders):
    if len(order_numbers) != 1 or order_numbers[0] not in orders:
        return False
    payment_words = get_words(payment["payer"] + " " + payment["note"])
    for word in get_words(orders[order_numbers[0]]["customer"]):
        if word not in payment_words:
            return False
    return check_answer(order_numbers, "none", payment, orders, paid_orders) == ""


# person picks orders, program says what is wrong with money, so words are always same
def name_problem(amount, order_numbers, orders, paid_orders, more_will_come):
    if order_numbers == []:
        return "no order"
    order_total = 0
    for order_number in order_numbers:
        order_total = order_total + orders[order_number]["amount"]
    if amount < order_total and more_will_come:
        return "part payment"
    if amount != order_total:
        return "wrong amount"
    for order_number in order_numbers:
        if order_number in paid_orders:
            return "paid twice"
    return "none"
