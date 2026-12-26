import math


def get_words(text):
    for sign in ",.#":
        text = text.replace(sign, " ")
    return text.lower().split()


# amount is one whole word, so 35.00 only fits 35.00
def get_order_words(order):
    text = str(order["order_number"]) + " " + order["customer"] + " " + order["item"]
    words = get_words(text) + ["euro" + str(order["amount"])]
    for name in get_words(order["customer"]):
        words.append("starts with " + name[0])
    return set(words)


def get_payment_words(payment):
    text = payment["payer"] + " " + payment["note"]
    words = get_words(text) + ["euro" + str(payment["amount"])]
    # "Lena F" can be Lena Fischer, so one letter is clue too
    for name in get_words(payment["payer"]):
        if len(name) == 1:
            words.append("starts with " + name)
    return set(words)


# remembers which orders have each word, so search does not read all orders every time
def make_word_list(orders):
    word_list = {}
    for order in orders:
        for word in get_order_words(order):
            if word not in word_list:
                word_list[word] = []
            word_list[word].append(order["order_number"])
    return word_list


# rare word says more than common word: "brennan" is better clue than "mug"
# meant_item comes from meaning.py, when customer used other word for item
def find_orders(payment, word_list, order_count, how_many, meant_item=""):
    points = {}
    for word in get_payment_words(payment) | set(get_words(meant_item)):
        if word in word_list:
            word_points = math.log(order_count / len(word_list[word]))
            for order_number in word_list[word]:
                points[order_number] = points.get(order_number, 0) + word_points

    # most points first. if points are same, newer order is first
    best_first = sorted(points, key=lambda order_number: (-points[order_number], -order_number))
    return best_first[:how_many]


# finds other payments of same person, like second half of one order
def find_other_payments(payment, waiting_payments):
    names = []
    for word in get_words(payment["payer"]):
        if len(word) > 1:
            names.append(word)

    other_payments = []
    for other in waiting_payments:
        if other["payment_number"] == payment["payment_number"]:
            continue
        other_words = get_words(other["payer"] + " " + other["note"])
        for name in names:
            if name in other_words:
                other_payments.append(other)
                break
    return other_payments
