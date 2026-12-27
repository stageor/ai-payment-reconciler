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

## 9. my search looked too good

- i made shop with 5000 orders and searched for 22 messy payments. right order was first 20 times
- why it was too good: when two orders had same points, smaller number came first. right orders all had small numbers
- how i fixed it: if points are same, newer order is first. 20 became 17
- later i added first letters of names, then it was 20 again, and this time honest
- lesson: when result is very good, first look for mistake in test

## 10. search by meaning

- customer writes "knapsack", shop calls it backpack. search by word can not find this
- small ai model turns text into 768 numbers, and texts with same meaning get similar numbers
- 12 new payments with other words: right order was in first 20 for 4 payments by word, 7 with meaning, 12 when i added first letters too
- lesson: simple rule for first letters helped more than ai model

## 11. ai compared payment with itself

- what broke: with search, practice went from 45 right to 40
- why: list of orders was short now, but list of waiting payments was long and had same payment in it. ai said gym payment matches exactly, but no order was shown
- how i fixed it: ai sees only other payments from people with similar name
- then ai was too careful: it named right order and still said not sure. now program accepts it, if whole name and exact amount fit and no other order fits just as good. result: 44 right

## 12. search made exam worse

- same exam, three runs: 38, 37 and 37 right, and 3 wrong each time. without search it was 43, 44, 43 and 0 wrong
- search was not problem, right order was always in list. ai answered worse with new question
- example: note was "lunch box of my cousin Mateo". ai said payer K. Cruz is not Mateo Cruz
- what i did: search is only for shops with more than 50 orders. smaller shop gets exactly same questions as before
- shop with 5000 orders: 38 out of 46 right, 1 wrong, 7 for person. simple rules alone find 20
- i did not change anything to get better exam number. exam is used now, so next change needs new exam
- lesson: do not add search only because everybody does it. measure first

## 13. web app

- page asks server about one payment after other. before, program had to finish all 26 first and nobody saw anything
- each answer is saved at once, so nothing is lost if i stop
- app asks ai exactly same questions as program in terminal. i compared them letter by letter, so exam result still counts
- live run in app: 20 payments by rules, 21 by ai, 5 for person

## 14. app said not paid, but order was paid

- what broke: noor paid hoodie in two halves. list for person still said "not paid", because program only looked for one payment that fits exactly
- person could choose this order again by mistake
- how i fixed it: program adds all payments of order together now
- lesson: ai was right here, my own simple code was wrong. test that part too

## 15. two visitors, one shop

- problem: everybody used same tables. if two people open app together, they change each other's payments
- how i fixed it: each visitor gets own schema, it is like own folder inside database. cookie remembers which one. old sql did not change at all
- shop is removed after one day, and there are never more than about 300
- cookie comes from browser and can be anything, so program accepts only names that it could have made itself

## 16. limit for ai

- online ai costs money for each question, so there is limit for one visitor and for whole day
- first idea was to count after answer. but then many people could ask at same moment and pass limit. now question is counted before ai gets it
- when limit is reached, person can still choose orders. app does not stop working

## 17. bigger model was not better

- online app needs model from cloud, because my laptop is not always on
- llama is much bigger than model on my laptop, but got only 40 on practice. it found right order, then wrote wrong word for problem
- my question was written for small model. other model reads same question in other way
- gpt-oss thinks before it answers. it got 44 on practice, so i chose it
- two other models could not be used, because their end date was already over or only three weeks away. check end date first
- i saved my choice on github before exam. exam: 44, 44, 44 right and 2, 2, 1 wrong
- wrong ones have right order, only word is wrong. i did not fix it after exam, because then exam is not honest anymore

## 18. app goes online

- parts: app and database are in canada, ai is in germany, image is on github
- i wanted database in spain, then belgium. both were full, so it is in canada. region must have free space and must allow student account
- what broke: github could not save image first time, it said denied. place for image was made only during that run. second run was fine
- what broke: app did not start. image has own start line "sh start.sh", and azure put it after my command. i gave program and its words separately, then it worked
- i found it in log of app. page said only "replicas are not ready", and that does not help
- first run online: all 46 practice payments were right. it is one run on practice data, so exam numbers stay the honest ones

## 19. list of jobs and workers

- problem: page asked ai for one payment after other. if somebody closed page, work stopped. big shop would need many hours with open page
- how i fixed it: button puts all payments in list in database, and workers take them from there. page only looks
- i use postgres for list, not extra program like redis. shop is small, and answer and end of job can be saved together, so there is never one without other
- danger 1: two workers take same payment. "for update skip locked" stops this. i removed it for test, and 8 workers did 31 jobs in place of 26
- danger 2: two workers give same order to two payments. now only one worker can save in one shop at same time, and it reads paid orders again just before saving
- danger 3: worker dies. it has payment only for 120 seconds, then other worker can take it
- danger 4: worker is only slow, not dead, and saves too late. each time payment is taken it gets new secret word, and old word does not work any more
- if ai is busy, payment waits 2, 4, 8, 16 seconds. after 5 tries person must decide
- also: ai still gets exactly same questions. i compared all of exam, before and after

## 20. i kill my own workers

- why: i said that nothing is lost if worker dies. somebody can ask how i know it
- crash test: 300 payments, 5 workers, and each second one of them is killed without warning
- pretend ai gives answers, so test is fast and costs nothing
- test must be able to fail. i removed rule that takes payments back from dead workers, and test found 33 lost payments
- what crash test can not see: two workers save in same shop at same moment. i removed that lock and crash test was still green, because dangerous moment is only some milliseconds. small test in test_jobs.py makes both workers wait for each other, and that one finds it
- lesson: big test with luck does not replace small test that makes exact bad moment
- also: tests have own database now. before, running app could take payments of tests
