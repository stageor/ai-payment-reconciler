import math
import os
import sys

from openai import APIConnectionError, NotFoundError, OpenAI

from find_orders import get_words

# small free model, it turns text into 768 numbers. texts with same meaning get similar numbers
meaning_model = "embeddinggemma"

# in my try notes without item got 0.55 or less, and most right items got more than 0.6
close_enough = 0.6

# inside docker compose.yaml gives other address of same ai
ai_address = os.environ.get("AI_ADDRESS", "http://localhost:11434/v1")
local_ai = OpenAI(base_url=ai_address, api_key="not-needed")


def get_numbers(texts):
    try:
        answer = local_ai.embeddings.create(model=meaning_model, input=texts, encoding_format="float")
    except APIConnectionError:
        sys.exit("ai is not running. open ollama app and start again.")
    except NotFoundError:
        sys.exit("model is missing. start this first: ollama pull " + meaning_model)
    all_numbers = []
    for row in answer.data:
        all_numbers.append(row.embedding)
    return all_numbers


# 1 means same meaning, near 0 means nothing in common
def get_closeness(first, second):
    together = 0
    first_length = 0
    second_length = 0
    for a, b in zip(first, second):
        together = together + a * b
        first_length = first_length + a * a
        second_length = second_length + b * b
    return together / math.sqrt(first_length * second_length)


def note_has_item(note, items):
    note_words = get_words(note)
    for item in items:
        for word in get_words(item):
            if word in note_words:
                return True
    return False


# gives closest item, or empty text if nothing is close enough
def pick_item(note_numbers, items, item_numbers):
    best_item = ""
    best_closeness = close_enough
    for item, one_item_numbers in zip(items, item_numbers):
        closeness = get_closeness(note_numbers, one_item_numbers)
        if closeness >= best_closeness:
            best_item = item
            best_closeness = closeness
    return best_item


# ai is only needed when note does not name item itself
def get_meant_item(note, items, item_numbers):
    if note_has_item(note, items):
        return ""
    return pick_item(get_numbers([note])[0], items, item_numbers)
