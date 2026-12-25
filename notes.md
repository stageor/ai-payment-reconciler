# what broke and how i fixed it

## 1. total money looked almost right

- what i saw: in first 42 payments shop got only 18.46 euro more than it should
- what was inside: two orders never paid, two paid twice, two wrong amounts, and two payments from strangers. mistakes hide each other
- lesson: checking only total money is not enough, each payment must be checked

## 2. why rules first and ai second

- rules match payment only if order number, amount and name are all same
- result: 20 out of 42 payments, all 20 are right
- why not ai for all: rules are faster and always give same answer. ai is only for 22 payments that rules can not understand

## 3. ai stopped at wrong order number

- what broke: customer wrote order 1062, real order is 1026. ai said order does not exist and stopped looking
- how i fixed it: question now says that customers make typing mistakes, so look at name, amount and item too
- result: 37 right became 40 right, out of 42

## 4. ai could not see other half

- what broke: note was "rest of hoodie", 17.50 euro. ai said no order costs 17.50
- why: i never showed other payments to ai, so it could not know that first half was already paid
- how i fixed it: question now has list of all waiting payments
- result: 40 right became 41 right, out of 42
- lesson: when ai is wrong, first check if it had all information

## 5. ai invented payment

- what broke: order costs 37.98, customer paid 32.98. ai said everything is fine, because customer paid 5 euro before. this payment does not exist
- how i fixed it: program counts money now, ai only reads words
- lesson: never let ai count money

## 6. telling ai to be careful was not enough

- i added 4 payments that nobody can match for sure, like payment from "Tom" when two toms ordered chess set. right answer is not sure
- question said wrong match is worse than no match. ai still guessed 3 out of 4
- worst one: Anna Weber paid, order is from Diego Lopez, and ai said that name matches
- how i fixed it: checks.py checks each answer. order must exist, amount must fit, name must fit, order must not be paid already, and no other order can fit just as good
- result: out of 46 payments 45 are right, 0 wrong, 1 waits for person
- be careful: i wrote checks after i saw these mistakes, so this number is too nice. real proof is exam with new payments

## 7. final exam

- exam has new customers, new items and new kinds of mess. i saved it on github before first run, and i did not change question or checks after it
- result of three runs: 43, 44 and 43 right out of 47. wrong: 0, 0 and 0. rest waits for person
- simple rules alone: 15 right
- same ai answers without checks: 41, 42 and 41 right, but 5, 4 and 5 wrong
- lesson: checks did not make ai smarter, they stopped it from doing damage

## 8. what tool still can not do

- 1.50 euro was missing, and ai said amount is exact. it happened in all three runs. money check stopped it
- customer paid same order again and wrote only "for the jacket". ai did not see that order is already paid
- customer wrote order number of other customer. ai stopped at this number, two times out of three for one payment and always for other one
- i do not fix these now, because then exam would not be honest any more
