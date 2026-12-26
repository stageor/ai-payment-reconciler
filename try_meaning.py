from meaning import get_closeness, get_numbers

items = ["hoodie", "calculator", "mug", "water bottle", "headphones", "desk lamp", "backpack", "notebook", "umbrella", "chess set"]

# note of customer, and item it really means. none means note has no item
notes = [
    ["the rucksack", "backpack"],
    ["school bag", "backpack"],
    ["hoody", "hoodie"],
    ["warm jumper with hood", "hoodie"],
    ["brolly", "umbrella"],
    ["rain thing", "umbrella"],
    ["earphones", "headphones"],
    ["hedphones", "headphones"],
    ["coffee cup", "mug"],
    ["flask for gym", "water bottle"],
    ["light for my table", "desk lamp"],
    ["copybook", "notebook"],
    ["board game", "chess set"],
    ["thing for maths exam", "calculator"],
    ["gym december", "none"],
    ["birthday dinner", "none"],
    ["both orders", "none"],
    ["for Grace", "none"],
]

item_numbers = get_numbers(items)
note_texts = []
for note, right_item in notes:
    note_texts.append(note)
note_numbers = get_numbers(note_texts)

right_count = 0
item_count = 0
for (note, right_item), numbers in zip(notes, note_numbers):
    closeness = []
    for item, one_item_numbers in zip(items, item_numbers):
        closeness.append([round(get_closeness(numbers, one_item_numbers), 2), item])
    closeness.sort(reverse=True)

    mark = ""
    if right_item != "none":
        item_count = item_count + 1
        mark = "wrong, it is " + right_item
        if closeness[0][1] == right_item:
            mark = "right"
            right_count = right_count + 1
    first = closeness[0][1] + " " + str(closeness[0][0])
    second = closeness[1][1] + " " + str(closeness[1][0])
    print(note.ljust(23), first.ljust(19), second.ljust(19), mark)

print()
print("right item is first:", right_count, "out of", item_count)
