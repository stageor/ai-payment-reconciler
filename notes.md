# what broke and how i fixed it

## 1. total money looked almost right

- what i saw: shop got only 18.46 euro more than it should
- what was inside: two orders never paid, two paid twice, two wrong amounts, and two payments from strangers. mistakes hide each other
- lesson: checking only total money is not enough, each payment must be checked

## 2. why rules first and ai second

- rules match payment only if order number, amount and name are all same
- result: 20 out of 42 payments, all 20 are right
- why not ai for all: rules are faster and always give same answer. ai is only for 22 payments that rules can not understand
