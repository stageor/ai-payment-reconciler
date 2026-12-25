import psycopg


# 5433 is door of database inside docker, see compose.yaml
def open_database():
    return psycopg.connect("host=127.0.0.1 port=5433 user=shop dbname=shop")
