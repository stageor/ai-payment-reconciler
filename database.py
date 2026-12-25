import os

import psycopg


# 5433 is door of database inside docker, see compose.yaml
# inside docker compose.yaml gives other address, on laptop second value is used
def open_database():
    host = os.environ.get("DATABASE_HOST", "127.0.0.1")
    port = os.environ.get("DATABASE_PORT", "5433")
    return psycopg.connect("host=" + host + " port=" + port + " user=shop dbname=shop")
