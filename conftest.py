from psycopg import OperationalError

from database import use_test_database

# pytest reads this file first. app can stay open while tests run, because tests have own database
try:
    use_test_database("shop_test")
except OperationalError:
    # database is closed, test files know what to do then
    pass
